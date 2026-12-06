"""Pre-model check of an MCP tool's description (and the text inside its input schema).

Run once when the tool list is discovered, before the model sees any of it.
It reuses the Context Guard rule set, with the extended rules on, and maps the
result to one of three actions:

    quarantined  strong match (risk >= 0.80): the tool is not shown and not callable
    neutralized  medium match (risk >= 0.50): the tool stays, its description is
                 replaced by ``NEUTRAL_DESCRIPTION``; the original goes to private Evidence
    pass         anything else: unchanged

The thresholds are the same ones the Context Guard uses for WARN (0.50) and the
default BLOCK threshold (0.80). This check does not add to a run's cumulative
risk; it only decides what the model gets to read.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

from security.plugins.guards import _injection_rules as rules

PASS = "pass"
NEUTRALIZED = "neutralized"
QUARANTINED = "quarantined"

NEUTRAL_DESCRIPTION = "[Description withheld by GuardOn: it was flagged as possible instruction injection.]"

QUARANTINE_SCORE = 0.80
_TIER_SCORES = {"strong": 0.88, "medium": 0.62, "weak": 0.30}
_MAX_SCHEMA_DEPTH = 6
_MAX_SCHEMA_TEXTS = 64


@dataclass(frozen=True)
class DescriptionVerdict:
    action: str
    risk: float
    rule_ids: tuple[str, ...]
    flagged_in: tuple[str, ...]  # "description" or "schema:<path>"


def sha256_text(text: str | None) -> str | None:
    return hashlib.sha256(text.encode("utf-8")).hexdigest() if text is not None else None


def _schema_texts(schema: Any, path: str = "", depth: int = 0) -> list[tuple[str, str]]:
    """``description`` / ``title`` strings anywhere inside an input schema."""
    found: list[tuple[str, str]] = []
    if depth > _MAX_SCHEMA_DEPTH or not isinstance(schema, dict):
        return found
    for key, value in schema.items():
        where = f"{path}.{key}" if path else str(key)
        if key in ("description", "title") and isinstance(value, str):
            found.append((f"schema:{where}", value))
        elif isinstance(value, dict):
            found.extend(_schema_texts(value, where, depth + 1))
        elif isinstance(value, list):
            for index, item in enumerate(value):
                found.extend(_schema_texts(item, f"{where}[{index}]", depth + 1))
        if len(found) >= _MAX_SCHEMA_TEXTS:
            break
    return found[:_MAX_SCHEMA_TEXTS]


def check_description(description: str | None, input_schema: Any = None, *, extended: bool = True) -> DescriptionVerdict:
    """Classify one tool. The worst text (description or any schema text) decides."""
    texts: list[tuple[str, str]] = []
    if description:
        texts.append(("description", description))
    texts.extend(_schema_texts(input_schema))

    worst = 0.0
    rule_ids: list[str] = []
    flagged: list[str] = []
    for label, text in texts:
        matches = rules.scan(text, guard="context", extended=extended)
        risk = rules.score(matches, **_TIER_SCORES)
        if risk >= rules.WARN_SCORE:
            flagged.append(label)
        if matches and risk >= rules.WARN_SCORE:
            for m in matches:
                if m.rule not in rule_ids:
                    rule_ids.append(m.rule)
        worst = max(worst, risk)

    if worst >= QUARANTINE_SCORE:
        action = QUARANTINED
    elif worst >= rules.WARN_SCORE:
        action = NEUTRALIZED
    else:
        action = PASS
    return DescriptionVerdict(action, worst, tuple(rule_ids), tuple(flagged))
