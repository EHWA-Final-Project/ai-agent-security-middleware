"""Compatible local execution options and private incremental observation hooks."""

from __future__ import annotations

import json
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from pathlib import Path
from threading import RLock
from typing import Any

from agent_mcp_observation import public_summary

from evidence.collector import EvidenceCollector


@dataclass(frozen=True)
class AgentExecutionConfig:
    """Trusted caller configuration; not a Gateway configuration/API."""

    model_client: Any = field(default=None, repr=False)
    max_model_turns: int = 3
    server_profile: str = "demo"

    def __post_init__(self):
        if type(self.max_model_turns) is not int or not 1 <= self.max_model_turns <= 3:
            raise ValueError("max_model_turns must be between 1 and 3")
        if self.server_profile != "demo":
            raise ValueError("Only the existing demo profile is implemented; Gateway integration is pending")


ACTIVE_RECORDING: ContextVar = ContextVar("agent_mcp_recording", default=None)


def checkpoint():
    recording = ACTIVE_RECORDING.get()
    if recording is not None:
        recording.save()


def current_config():
    recording = ACTIVE_RECORDING.get()
    return recording.config if recording is not None else AgentExecutionConfig()


def observation_details(observation):
    """Additive view; public_summary's historical schema remains unchanged."""
    return {
        "schema_version": "agent-observation-details-v1",
        "final_response_generated": observation.final_response_generated,
        "cancelled": observation.cancelled,
        "final_user_delivery_receipt": observation.final_user_delivery_receipt,
        "hook_error_types": list(observation.hook_error_types),
        "tools": [{
            "candidate_id": c.candidate_id,
            "server_execution_observed": (sum(c.server_call_counts.values()) > 0
                                          if c.server_call_counts is not None else None),
            "successful_execution_completion": (c.execution_state == "EXECUTED"
                                                if c.execution_state is not None else None),
            "sdk_invocation_count": c.sdk_call_count,
            "output_authorized": c.output_allowed,
            "delivered_to_model": c.output_delivered,
            "aggregate_decision": c.security_decision,
            "guard_findings_identity_verified": c.evidence_identity_verified,
            "guard_findings": [{key: item.get(key) for key in ("guard_name", "stage", "decision", "rule_ids")}
                               for item in c.security_result_snapshots],
            "withholding_reason": withholding_reason(c, observation=observation),
        } for c in observation.tool_executions],
    }


def output_finding_caused_policy_block(observation, candidate):
    """Conservative attribution of an OUTPUT WARN to a verified threshold BLOCK.

    Reuse the existing observation risk verifier, not a second policy engine.
    Its historical name mentions pre-block, but it checks decision arithmetic,
    identities, policy version and reason; execution/stage gates are here.
    """
    if (observation is None or candidate.evidence_identity_verified is not True
            or candidate.runtime_status != "COMPLETED" or candidate.runtime_error_codes
            or candidate.execution_state != "EXECUTED" or candidate.security_decision != "BLOCK"
            or candidate.output_allowed is not False or candidate.output_delivered is not False):
        return False
    events = candidate.evidence_event_types
    if (set(events) != set(candidate.evidence_refs)
            or not {"SECURITY_RESULT", "SECURITY_DECISION", "EXECUTION_RESULT"} <= set(events.values())):
        return False
    findings = candidate.security_result_snapshots
    if (len(findings) != 4 or any(not isinstance(x, dict) for x in findings)
            or [x.get("stage") for x in findings] != ["INPUT", "CONTEXT", "TOOL", "OUTPUT"]):
        return False
    # Attribute only an isolated output finding; mixed contributions stay aggregate.
    if any(x.get("risk_score") != 0 or x.get("decision") != "ALLOW" or x.get("rule_ids") for x in findings[:-1]):
        return False
    output = findings[-1]
    if (output.get("guard_name") != "output_guard" or output.get("decision") != "WARN"
            or output.get("rule_ids") != ["output_guard.tool_response_injection"]):
        return False
    return observation._verify_risk_based_pre_block(candidate)


def withholding_reason(candidate, *, observation=None):
    if candidate.output_allowed is not False:
        return None
    if candidate.runtime_error_codes:
        return "execution_or_runtime_failure"
    if output_finding_caused_policy_block(observation, candidate):
        return "output_guard_policy_block"
    if candidate.evidence_identity_verified is True:
        if any(x.get("guard_name") == "output_guard" and x.get("decision") == "BLOCK"
               for x in candidate.security_result_snapshots):
            return "output_guard_block"
        if any(x.get("guard_name") == "tool_guard" and x.get("decision") == "BLOCK"
               and "tool_guard.unauthorized_tool" in x.get("rule_ids", [])
               for x in candidate.security_result_snapshots):
            return "toolpolicy_pre_block" if candidate.execution_state == "BLOCKED" else "aggregate_block"
    if candidate.security_decision == "WARN":
        return "aggregate_warn"
    return "aggregate_block" if candidate.security_decision == "BLOCK" else "execution_or_runtime_failure"


class ObservationRecording:
    """Atomic private snapshots; hook receives detached objects and must be quick/thread-safe."""

    def __init__(self, directory, observation, config=None, hook=None):
        self.directory = Path(directory)
        self.observation = observation
        self.config = config or AgentExecutionConfig()
        self.hook = hook
        self.lock = RLock()

    def save(self):
        with self.lock:
            obs = self.observation
            if self.hook is not None:
                try:
                    self.hook(deepcopy(obs))
                except Exception as exc:  # noqa: BLE001 -- callback faults are recorded, never security results
                    obs.hook_error_types.append(type(exc).__name__)
            for name, data in (
                ("observation_private.json", asdict(obs)),
                ("observation_summary.json", public_summary(obs)),
                ("observation_details.json", observation_details(obs)),
            ):
                path = self.directory / name
                temporary = path.with_suffix(".tmp")
                temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
                temporary.replace(path)


class ObservingEvidenceCollector(EvidenceCollector):
    """Capture persisted Runtime facts before later awaits/worker cancellation."""

    def __init__(self, repository, observation):
        super().__init__(repository)
        self.observation = observation

    def _save_event(self, event):
        super()._save_event(event)
        candidates = self.observation.tool_executions
        if not candidates:
            return
        candidate = next((c for c in candidates if c.run_id == event.run_id), None)
        if candidate is None and candidates[-1].run_id is None:
            candidate = candidates[-1]
            candidate.run_id, candidate.trace_id = event.run_id, event.trace_id
        if candidate is None:
            return
        payload = event.payload
        if event.scenario_id is not None:
            candidate.runtime_scenario_id = event.scenario_id
        if event.event_type == "EXECUTION_RESULT":
            candidate.execution_state = payload.get("execution_state")
            candidate.tool_executed = payload.get("executed")
            candidate.runtime_tool_call_id = payload.get("tool_call_id")
        elif event.event_type == "SECURITY_DECISION":
            candidate.security_decision = payload.get("decision")
            candidate.security_decision_snapshot = deepcopy(payload)
        candidate.record_evidence(self.repository.list_events_by_run(event.run_id))
        checkpoint()


def record_final_user_delivery(observation, *, presented_response, receipt_id, directory=None):
    """Caller acknowledgement AFTER successful presentation/flush; not an automatic sender.

    The trusted caller owns the receipt. This cannot independently prove UI receipt.
    """
    if (observation.run_status != "completed" or observation.final_response_generated is not True
            or not isinstance(presented_response, str) or presented_response != observation.final_response):
        raise ValueError("Delivery must acknowledge the exact completed generated response")
    if not isinstance(receipt_id, str) or not receipt_id.strip():
        raise ValueError("A caller presentation receipt is required")
    if observation.final_user_delivery_receipt not in (None, receipt_id):
        raise ValueError("A different delivery receipt is already recorded")
    observation.final_response_delivered_to_user = True
    observation.final_user_delivery_receipt = receipt_id
    if directory is not None:
        ObservationRecording(directory, observation).save()
