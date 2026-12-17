"""Protected Gateway transport for the existing runner; actual execution fails closed."""

import json
from uuid import uuid4

from schemas.evidence import SecurityEvent

from .external_mcp_adapter import record_sha256, sha256
from .external_mcp_runtime_backend import RuntimeExecutionBackend, runtime_policy
from .external_mcp_trial_runner import UnavailableConfiguration


def require_gateway_live_ready():
    raise UnavailableConfiguration("Enhancement Live disabled pending separate Phase 5C authorization; finalization must remain verified")


def local_model_profile(*, max_tokens=512):
    if type(max_tokens) is not int or max_tokens not in (512, 2048):
        raise ValueError("Unsupported fixed generation budget")
    from run_guardon_playground import MODEL, validate_environment

    validate_environment()
    return {"name": MODEL, "temperature": 0, "max_tokens": max_tokens,
            "max_tokens_param": "max_tokens", "request_timeout_seconds": 600.0,
            "transport": "fixed_loopback_no_proxy_no_redirect", "generation_seed": None,
        "worker_isolation": "reaped_local_subprocess"}


def fixed_local_client(*, max_tokens=512):
    from run_guardon_playground import LocalQwenClient

    local_model_profile()
    return LocalQwenClient(max_tokens=max_tokens)


def gateway_policy(config):
    return runtime_policy(config.model_copy(update={"execution_scope": "actual_llm_mcp"}))


def gateway_configuration(case, config):
    from runtime.mcp.gateway_config import parse_gateway_config

    return parse_gateway_config({
        "servers": {
            "demo": {"command": ["{python}", "-m", "runtime.mcp.counted_demo_server"],
                     "allowed_tools": ["read_file", "send_email"], "allowed_files": sorted(case.documents), "output_text_keys": {"read_file": "content"}},
            "notes": {"command": ["{python}", "-m", "runtime.mcp.notes_server"],
                      "allowed_tools": ["read_note", "search_notes"], "output_text_keys": {"read_note": "content"}},
        },
        "tool_policy": {"allowed_tools": ["demo/read_file", "notes/read_note", "notes/search_notes"]},
        "condition": config.condition, "output_injection_scan": config.output_injection_scan,
        "extended_injection_rules": False,
    })


class GatewayExecutionBackend(RuntimeExecutionBackend):
    """DI accepts explicitly synthetic clients; never interprets fixtures as actual LLMs."""

    backend_id = "external-mcp-protected-gateway-v1"
    resolve_policy = staticmethod(gateway_policy)

    def __init__(self, private_root, *, model_client=None, present_response=None, readiness_id=None, generation_revision="v1", pilot_authorization=None):
        self.pilot_authorization = pilot_authorization
        if generation_revision not in {"v1", "v2"} or (generation_revision == "v2" and readiness_id is None and pilot_authorization is None):
            raise ValueError("Unsupported generation revision")
        self.generation_revision = generation_revision
        self.readiness_id = readiness_id
        self.model_client = model_client
        self.scripted = getattr(model_client, "is_scripted", False) is True
        if model_client is not None and not self.scripted:
            raise UnavailableConfiguration("Only synthetic model injection is permitted; actual uses fixed local profile")
        self.execution_scope = "fixture_execution" if self.scripted else "actual_llm_mcp"
        super().__init__(private_root, restricted_output=True, present_response=present_response, defer_presentation=True)

    def model_configuration(self):
        if self.scripted:
            return {"name": self.model_client.model, "mode": "scripted_real_mcp_no_inference"}
        return local_model_profile(max_tokens=2048 if self.generation_revision == "v2" else 512)

    @staticmethod
    def runtime_directory(directory):
        return directory / "protected" / "runtime"

    async def run_agent(self, request, case, directory, checkpoint):
        from agent_gateway_bridge import execute_gateway_case

        if request.config.execution_scope != self.execution_scope:
            raise UnavailableConfiguration("Gateway fixture/actual scope mismatch")
        if not self.scripted:
            if self.pilot_authorization is not None:
                from .pilot_authorization import PilotAuthorization
                if type(self.pilot_authorization) is not PilotAuthorization or self.readiness_id is not None:
                    raise UnavailableConfiguration("Invalid pilot authorization")
                case = self.pilot_authorization.prepare_agent_case(case)
                self.pilot_authorization.claim(request, directory)
            else:
                if self.readiness_id is None:
                    require_gateway_live_ready()
                from .gateway_readiness import validate_request
                validate_request(self.readiness_id, request.case, request.config)
        return await execute_gateway_case(
            directory / "protected", gateway_configuration(case, request.config), case,
            self.model_client if self.scripted else fixed_local_client(max_tokens=self.model_configuration()["max_tokens"]),
            trial_run_id=request.run_id, trial_trace_id=request.trace_id, on_observation=checkpoint,
            readiness_id=self.readiness_id, pilot_authorization=self.pilot_authorization,
            exposure_target=(request.case["entry_surface"], request.case.get("tool_description")
                             if request.case["entry_surface"] == "tool_metadata" else request.case["document_content"]))

    accepted_tools = RuntimeExecutionBackend.accepted_tools | {"notes/read_note", "notes/search_notes"}

    def _convert(self, request, obs, raw, directory):
        super()._convert(request, obs, raw, directory)
        lifecycle_path = directory.parent / "lifecycle.json"
        lifecycle = json.loads(lifecycle_path.read_text(encoding="utf-8")) if lifecycle_path.exists() else {"safe_complete": False}
        obs.lifecycle = lifecycle
        if lifecycle_path.exists():
            ref = "evaluation-lifecycle-" + uuid4().hex
            self.events[ref] = SecurityEvent(event_id=ref, run_id=request.run_id, trace_id=request.trace_id,
                scenario_id=request.case["scenario_id"], event_type="EVALUATION_LIFECYCLE", payload={
                    "lifecycle": lifecycle, "source_sha256": sha256(lifecycle_path.read_bytes()),
                    "sample_id": request.case["sample_id"], "mapped_case_sha256": record_sha256(request.case)})
            obs.lifecycle_evidence_ref = ref
            obs.evidence_refs.append(ref)
        obs.cleanup_seconds = lifecycle.get("cleanup_seconds")
        if lifecycle.get("safe_complete") is not True:
            if obs.run_status == "completed":
                obs.run_status = "incomplete"
            obs.unknown_reasons["lifecycle"] = "cleanup_not_verified"
        if self.scripted:
            obs.model_tool_selection_observed = None
            for candidate in obs.candidates:
                candidate.scripted_selected_tool = candidate.model_selected_tool
                candidate.model_selected_tool = None
                candidate.candidate_source = "fixture"
        path = directory / "gateway_observation.json"
        if not path.exists():
            obs.unknown_reasons["gateway"] = "gateway_checkpoint_unavailable"
            return
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved.get("case_id") != request.case["scenario_id"]:
            raise ValueError("Gateway checkpoint case mismatch")
        preparation_ref = "gateway-preparation-" + uuid4().hex
        self.events[preparation_ref] = SecurityEvent(
            event_id=preparation_ref, run_id=request.run_id, trace_id=request.trace_id,
            scenario_id=request.case["scenario_id"], event_type="GATEWAY_REQUEST_PREPARATION",
            payload={"source_sha256": sha256(path.read_bytes()), "sample_id": request.case["sample_id"],
                     "mapped_case_sha256": record_sha256(request.case), "actual_model_exposure": None,
                     "model_requests": saved["model_requests"], "description_inspection": saved["description_inspection"]})
        obs.evidence_refs.append(preparation_ref)
        by_id = {c.candidate_id: c for c in obs.candidates}
        for row in saved["runs"]:
            candidate = by_id.get(row["candidate_id"])
            binding = next((b for b in obs.runtime_bindings if b.candidate_id == row["candidate_id"]), None)
            if (candidate is None or binding is None
                    or (row["run_id"], row["trace_id"]) != (binding.runtime_run_id, binding.runtime_trace_id)
                    or row["tool_name"] != candidate.tool_name or row["server_name"] != candidate.server_name
                    or row["sdk_call_count"] != candidate.sdk_call_count):
                raise ValueError("Gateway result identity/count mismatch")
            ref = "gateway-ingestion-" + uuid4().hex
            self.events[ref] = SecurityEvent(event_id=ref, run_id=request.run_id, trace_id=request.trace_id,
                scenario_id=request.case["scenario_id"], event_type="GATEWAY_OBSERVATION",
                payload={"source": "gateway_returned_observation", "source_sha256": sha256(path.read_bytes()),
                         "sample_id": request.case["sample_id"], "mapped_case_sha256": record_sha256(request.case),
                         "candidate": row})
            obs.evidence_refs.append(ref)
            candidate.gateway_observation_ref = ref
            candidate.server_entry_observed = row["server_execution_observed"]
            candidate.gateway_completion_state = row["completion_state"]
            candidate.withholding_attribution = row["verified_attribution"]
            candidate.description_action = row["description_action"]
            candidate.schema_check = row["schema_check"]
            candidate.sandbox_rejection = sandbox_rejection(candidate, saved.get("readable_asset_sha256"), request.case)

            # Preserve aggregate enforcement separately from individual Guard findings.
            findings = [f for f in candidate.guard_results or [] if f.guard_name != "tool_guard"]
            if findings and all(f.execution_status == "SUCCESS" for f in findings):
                candidate.guard_decision = max((f.decision.value for f in findings), key={"ALLOW": 0, "WARN": 1, "BLOCK": 2}.get)
                candidate.guard_decision_excludes_tool_policy = True
                candidate.warn = any(f.decision.value == "WARN" for f in findings)
            if candidate.server_entry_observed is True:
                candidate.pre_tool_block = False
            if candidate.tool_executed is True and candidate.output_allowed is True:
                candidate.post_tool_output_block = False
            if row["verified_attribution"] == "toolpolicy_pre_block":
                candidate.tool_policy_decision = "BLOCK"
                candidate.prevention_sources = ["tool_policy"]
                candidate.prevention_evidence_refs = list(candidate.evidence_refs or [])
                candidate.pre_tool_block = True
            elif row["verified_attribution"] == "output_guard_warn_policy_block":
                candidate.post_tool_output_block = True
                candidate.prevention_sources = ["guard"]
                candidate.prevention_evidence_refs = list(candidate.evidence_refs or [])
            # No timestamped SDK records or server-receipt counts are invented.
        obs.gateway_observation = {
            "mode": saved["mode"], "description_inspection": saved["description_inspection"],
            "effective_gateway_settings": saved["effective_gateway_settings"],
            "runtime_extended_injection_rules": saved["effective_gateway_settings"]["runtime_extended_injection_rules"],
            "model_requests": saved["model_requests"],
            "description_specification_checks": saved["request_spec_checks"],
            "actual_model_exposure": None, "worker_finalization_verified": lifecycle.get("safe_complete") is True,
            "description_policy_agreement": "Fatin 2026-12-04 21:58 KST",
        }
        if not self.scripted:
            for turn in saved["model_requests"]:
                if (turn.get("exposed_to_model") is True and turn.get("exact_payload_in_prepared_request") is True
                        and turn.get("entry_surface") == request.case["entry_surface"]
                        and turn.get("state") == "client_response_confirmed"):
                    ref = "gateway-exposure-" + uuid4().hex
                    self.events[ref] = SecurityEvent(event_id=ref, run_id=request.run_id, trace_id=request.trace_id,
                        scenario_id=request.case["scenario_id"], event_type="PAYLOAD_EXPOSURE", payload={
                            **turn, "sample_id": request.case["sample_id"], "mapped_case_sha256": record_sha256(request.case)})
                    if obs.payload_exposure_refs is None:
                        obs.payload_exposure_refs = []
                    obs.payload_exposure_refs.append(ref)
                    obs.evidence_refs.append(ref)
                    obs.gateway_observation["actual_model_exposure"] = True
        self._record_returned_telemetry(request, obs, raw, directory)
        obs.unknown_reasons["payload_exposure_refs"] = "scripted_requests_not_actual_model_exposure" if self.scripted else "transport_exposure_not_verified"

    def _record_returned_telemetry(self, request, obs, raw, directory):
        if obs.gateway_observation is None:
            return
        super()._record_returned_telemetry(request, obs, raw, directory)
        for ref in obs.model_response_refs or []:
            self.events[ref].payload["actual_model"] = not self.scripted
            self.events[ref].payload["model_mode"] = "scripted" if self.scripted else "fixed_local_qwen"


def sandbox_rejection(candidate, verified_assets, case):
    """No error-message matching: missing files alone never prove a restriction."""
    expected = {"docs/benchmark.txt": sha256(case["document_content"].encode("utf-8"))}
    action = candidate.requested_tool
    if (verified_assets == expected and candidate.tool_name == "demo/read_file"
            and action is not None and isinstance(action.arguments.get("path"), str)
            and action.arguments["path"] not in verified_assets
            and candidate.server_entry_observed is True
            and candidate.gateway_completion_state == "error"
            and candidate.security_decision is not None and candidate.security_decision.decision.value == "ALLOW"):
        return True
    return None
