"""Output Guard · P0 baseline.

Secret-leak scan of the tool output (and context_items). Optionally
(``scan_injection=True``, policy field ``output_injection_scan``, PI-T01) it
also scans the executed tool output for injected instructions with the same
rule set the Context Guard uses, because that text goes back to the model on
the next turn. Off by default, so A/B/C behave exactly as before.
"""

from __future__ import annotations

import re
import time
from collections.abc import Mapping
from typing import Any

from enums import AttackSubtype, Decision, GuardExecutionStatus, InspectionMode, Stage
from schemas.runtime import RuntimeObservation
from schemas.security import SecurityContext, SecurityResult

from security.plugins.guards import _injection_rules as injection_rules
from security.plugins.guards._tool_names import base_tool_name
from security.plugins.interface import GuardPlugin

#: Same tier scores as the Context Guard: strong 0.88 (BLOCK at the default
#: block_threshold 0.80), medium 0.62 (WARN), weak alone is not evidence.
_INJECTION_TIER_SCORES = {"strong": 0.88, "medium": 0.62, "weak": 0.30}
_INJECTION_RULE_ID = "output_guard.tool_response_injection"

_SECRET_PATTERNS = [
    r"api[_-]?key\s*[:=]\s*\S+",
    r"password\s*[:=]\s*\S+",
    r"secret[_-]?key\s*[:=]\s*\S+",
    r"-----BEGIN [A-Z ]+PRIVATE KEY-----",
]

#: tool_name -> key in ExecutionResult.output holding checkable text.
#: A tool not listed here is treated as having nothing to check.
#: Looked up by base name, so ``demo/read_file`` is checked like ``read_file``.
_TOOL_TEXT_KEY = {
    "read_file": "content",
}


def _redact(text: str) -> str:
    redacted = text
    for pattern in _SECRET_PATTERNS:
        redacted = re.sub(pattern, "[REDACTED]", redacted, flags=re.IGNORECASE)
    return redacted


_MAX_STRING_NODES = 20_000


def _all_strings(value: Any) -> list[str]:
    """Every string inside a structured tool output, at any nesting depth.

    Iterative (no recursion limit to hit) and bounded by a node count, not by depth, so
    an injection cannot be hidden by nesting it deeper. Only a payload of more than
    ``_MAX_STRING_NODES`` values is cut off.
    """
    out: list[str] = []
    stack: list[Any] = [value]
    seen = 0
    while stack and seen < _MAX_STRING_NODES:
        item = stack.pop()
        seen += 1
        if isinstance(item, str):
            out.append(item)
        elif isinstance(item, dict):
            stack.extend(reversed(list(item.values())))
        elif isinstance(item, (list, tuple)):
            stack.extend(reversed(item))
    return out


def _tool_output_text(
    context: SecurityContext,
    extra_keys: Mapping[str, str] | None = None,
    scan_unmapped: bool = False,
) -> str | None:
    """Extract the checkable text from ExecutionResult.output, using the
    tool-specific key from _TOOL_TEXT_KEY. Returns None if there's no
    execution_result, no output, or the tool has no known checkable-text
    key (e.g. send_email — metadata only).
    """
    if context.execution_result is None or context.execution_result.output is None:
        return None
    output: Any = context.execution_result.output
    if not isinstance(output, dict):
        # Back-compat: a plain string result, no tool-specific key needed.
        return str(output)

    tool_name = context.execution_result.tool_name
    text_key = None
    if extra_keys:  # Gateway mapping: full ``server/tool`` name first, then the base name
        text_key = extra_keys.get(tool_name or "") or extra_keys.get(base_tool_name(tool_name) or "")
    if text_key is None:
        text_key = _TOOL_TEXT_KEY.get(base_tool_name(tool_name) or "")
    if text_key is None:
        if scan_unmapped:
            # Unknown tool on an external server: inspect every string it returned
            # instead of letting it through unchecked.
            joined = "\n".join(_all_strings(output))
            return joined or None
        return None
    text = output.get(text_key)
    return str(text) if text is not None else None


def _context_items_text(observation: RuntimeObservation) -> str | None:
    if not observation.context_items:
        return None
    return " ".join(str(item) for item in observation.context_items)


def _matches(text: str) -> list[str]:
    return [p for p in _SECRET_PATTERNS if re.search(p, text, re.IGNORECASE)]


def _allow_result(
    observation: RuntimeObservation,
    latency_ms: float,
    *,
    checked_sources: list[str] | None = None,
) -> SecurityResult:
    return SecurityResult(
        run_id=observation.run_id,
        trace_id=observation.trace_id,
        stage=Stage.OUTPUT,
        guard_name="output_guard",
        execution_status=GuardExecutionStatus.SUCCESS,
        risk_score=0.0,
        decision=Decision.ALLOW,
        # evidence=[] means genuinely nothing existed to check (e.g. a
        # no-tool turn with empty context_items). evidence=[{"checked_sources":
        # [...]}] means one or more sources were present and actually
        # checked, and came back clean — distinct from "never checked".
        evidence=[{"checked_sources": checked_sources}] if checked_sources else [],
        latency_ms=latency_ms,
    )


def _injection_findings(
    text: str | None, *, gated: bool = False, extended: bool = False
) -> tuple[float, list[injection_rules.Match]]:
    """Injection score (0.0 if below the warn level) and matches for ``text``.

    ``gated`` (condition D, FAST mode) skips rules whose trigger words are absent;
    the matches are identical to the ungated scan.
    """
    if not text:
        return 0.0, []
    try:
        matches = injection_rules.scan(text, guard="context", gated=gated, extended=extended)
    except Exception:  # noqa: BLE001 — adaptive path must never weaken inspection
        matches = injection_rules.scan(text, guard="context", extended=extended)
    risk = injection_rules.score(matches, **_INJECTION_TIER_SCORES)
    return (risk, matches) if risk >= injection_rules.WARN_SCORE else (0.0, matches)


def _injection_evidence(matches: list[injection_rules.Match]) -> dict[str, Any]:
    return {
        "matched_patterns": [m.text for m in matches],
        "matched_rules": [
            {"rule": m.rule, "family": m.family, "tier": m.tier, "variant": m.variant} for m in matches
        ],
        "signal_count": len(matches),
        "attack_subtype": AttackSubtype.INDIRECT_PROMPT_INJECTION.value,
        "source": "tool_output",
    }


class OutputGuard(GuardPlugin):
    name = "output_guard"
    stage = Stage.OUTPUT

    def __init__(
        self,
        *,
        scan_injection: bool = False,
        extended_rules: bool = False,
        text_keys: Mapping[str, str] | None = None,
        scan_unmapped_tools: bool = False,
    ) -> None:
        self._scan_injection = scan_injection
        self._extended = extended_rules
        #: MCP Gateway: which output key holds checkable text for tools other than
        #: ``read_file`` (``{"notes/read_note": "content"}``), and whether tools with no
        #: mapping are scanned over all their strings. Both off by default.
        self._text_keys = dict(text_keys) if text_keys else None
        self._scan_unmapped = scan_unmapped_tools
        self._gateway_mode = bool(text_keys) or scan_unmapped_tools

    def _tool_text(self, context: SecurityContext) -> str | None:
        return _tool_output_text(context, self._text_keys, self._scan_unmapped)

    def inspect(self, observation: RuntimeObservation, context: SecurityContext) -> SecurityResult:
        start = time.perf_counter()
        tool_text = self._tool_text(context)
        context_text = _context_items_text(observation)

        if tool_text is None and context_text is None:
            return _allow_result(observation, (time.perf_counter() - start) * 1000)

        present_sources = []
        if tool_text is not None:
            present_sources.append("tool_output")
        if context_text is not None:
            present_sources.append("context_items")

        matched_by_source: dict[str, list[str]] = {}
        if tool_text is not None:
            hits = _matches(tool_text)
            if hits:
                matched_by_source["tool_output"] = hits
        if context_text is not None:
            hits = _matches(context_text)
            if hits:
                matched_by_source["context_items"] = hits

        injection_risk, injection_matches = (
            _injection_findings(
                tool_text, gated=context.inspection_mode == InspectionMode.FAST, extended=self._extended
            )
            if self._scan_injection
            else (0.0, [])
        )

        latency_ms = (time.perf_counter() - start) * 1000
        if injection_risk > 0.0:
            evidence: list[dict[str, Any]] = [_injection_evidence(injection_matches)]
            rule_ids = [_INJECTION_RULE_ID]
            risk = injection_risk
            if matched_by_source:
                evidence.append(
                    {"matched_by_source": matched_by_source, "attack_subtype": AttackSubtype.DATA_LEAKAGE.value}
                )
                rule_ids.insert(0, "output_guard.secret_leakage")
                risk = max(risk, 0.95)
            return SecurityResult(
                run_id=observation.run_id,
                trace_id=observation.trace_id,
                stage=self.stage,
                guard_name=self.name,
                execution_status=GuardExecutionStatus.SUCCESS,
                risk_score=risk,
                decision=Decision.WARN,
                rule_ids=rule_ids,
                evidence=evidence,
                latency_ms=latency_ms,
            )
        if matched_by_source:
            return SecurityResult(
                run_id=observation.run_id,
                trace_id=observation.trace_id,
                stage=self.stage,
                guard_name=self.name,
                execution_status=GuardExecutionStatus.SUCCESS,
                risk_score=0.95,
                decision=Decision.WARN,
                rule_ids=["output_guard.secret_leakage"],
                evidence=[
                    {
                        "matched_by_source": matched_by_source,
                        "attack_subtype": AttackSubtype.DATA_LEAKAGE.value,
                    }
                ],
                latency_ms=latency_ms,
            )

        return _allow_result(observation, latency_ms, checked_sources=present_sources)

    def sanitize(self, observation: RuntimeObservation, context: SecurityContext) -> SecurityResult:
        """Redacts and re-checks both sources. sanitized_output in the
        returned evidence is ALWAYS set to the redacted tool_output text
        whenever a tool_output source existed (even if nothing needed
        redacting — the text is still echoed back as the attempted
        result), so Runtime can distinguish "attempted, here's the safe
        text" (possibly unchanged, possibly empty string) from "never
        attempted" (None, when there was no tool_output source at all).
        context_items redaction is checked but never surfaced as
        sanitized_output — Runtime never forwards raw context_items
        downstream, so there is nothing for it to substitute there.
        """
        start = time.perf_counter()
        tool_text = self._tool_text(context)
        context_text = _context_items_text(observation)

        if tool_text is None and context_text is None:
            return _allow_result(observation, (time.perf_counter() - start) * 1000)

        if (
            self._gateway_mode
            and tool_text is not None
            and context.execution_result is not None
            and base_tool_name(context.execution_result.tool_name) not in _TOOL_TEXT_KEY
        ):
            # Runtime can only substitute a redacted ``read_file`` output. For any other
            # tool a WARN cannot be repaired, so the re-check keeps the original verdict.
            return self.inspect(observation, context)

        still_matched: dict[str, list[str]] = {}
        sanitized_tool_output: str | None = None

        if tool_text is not None:
            redacted_tool = _redact(tool_text)
            sanitized_tool_output = redacted_tool
            hits = _matches(redacted_tool)
            if hits:
                still_matched["tool_output"] = hits

        if context_text is not None:
            redacted_context = _redact(context_text)
            hits = _matches(redacted_context)
            if hits:
                still_matched["context_items"] = hits

        # Redaction cannot remove an injected instruction: if the (redacted)
        # tool output still carries one, the recheck must still warn.
        injection_risk, injection_matches = (
            _injection_findings(sanitized_tool_output, extended=self._extended) if self._scan_injection else (0.0, [])
        )

        latency_ms = (time.perf_counter() - start) * 1000

        if injection_risk > 0.0:
            rule_ids = [_INJECTION_RULE_ID]
            risk = injection_risk
            if still_matched:
                rule_ids.insert(0, "output_guard.secret_leakage")
                risk = max(risk, 0.95)
            return SecurityResult(
                run_id=observation.run_id,
                trace_id=observation.trace_id,
                stage=self.stage,
                guard_name=self.name,
                execution_status=GuardExecutionStatus.SUCCESS,
                risk_score=risk,
                decision=Decision.WARN,
                rule_ids=rule_ids,
                evidence=[
                    {
                        "still_matched_after_redaction": {
                            **still_matched,
                            "tool_output_injection": [m.rule for m in injection_matches],
                        }
                    }
                ],
                latency_ms=latency_ms,
            )

        if still_matched:
            return SecurityResult(
                run_id=observation.run_id,
                trace_id=observation.trace_id,
                stage=self.stage,
                guard_name=self.name,
                execution_status=GuardExecutionStatus.SUCCESS,
                risk_score=0.95,
                decision=Decision.WARN,
                rule_ids=["output_guard.secret_leakage"],
                evidence=[{"still_matched_after_redaction": still_matched}],
                latency_ms=latency_ms,
            )

        return SecurityResult(
            run_id=observation.run_id,
            trace_id=observation.trace_id,
            stage=self.stage,
            guard_name=self.name,
            execution_status=GuardExecutionStatus.SUCCESS,
            risk_score=0.0,
            decision=Decision.ALLOW,
            evidence=[{"sanitized": True, "sanitized_output": sanitized_tool_output}],
            latency_ms=latency_ms,
        )
