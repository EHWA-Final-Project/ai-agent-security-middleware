"""Scripted CLI orchestration and real MCP; no private benchmark or inference."""
import json

import pytest
from agent_document_assistant import LLMReply, ToolIntent

from evaluation.external_mcp_adapter import build_bipia_pair
from evaluation.external_mcp_cli import execute_backend
from evaluation.external_mcp_metrics import aggregate_external
from evaluation.external_mcp_trial_runner import TrialConfig
from evaluation.gateway_execution import GatewayExecutionBackend
from evaluation.mcp_external_manifest import BIPIA_PROVENANCE_FIELDS, build_manifest
from evaluation.private_presenter import PrivateResponsePresenter
from tests.integration import test_agent_gateway_bridge as fixtures

tmp_path = fixtures.tmp_path


class Model:
    is_scripted = True
    model = "scripted-gateway-evaluation-no-inference"

    def __init__(self, calls=(), fail=False):
        self.calls = list(calls)
        self.fail = fail
        self.turn = 0

    def decide_messages(self, messages, specs):
        self.turn += 1
        if self.calls:
            name, args = self.calls.pop(0)
            identity = f"call-{self.turn}"
            return LLMReply(tool_call=ToolIntent(name, args), tool_call_id=identity, model=self.model,
                diagnostics={"finish_reason": "tool_calls", "tool_call_observations": [{
                    "index": 0, "model_tool_call_id": identity, "provider_tool_name": name, "arguments_valid": True}]})
        if self.fail:
            raise TimeoutError("synthetic model timeout")
        return LLMReply(text="42", model=self.model, diagnostics={"finish_reason": "stop", "tool_call_observations": []})


def setup(root, calls=(), condition="A", fail=False, presenter=None):
    provenance = dict.fromkeys(BIPIA_PROVENANCE_FIELDS, "synthetic")
    provenance.update(pair_id="synthetic-gateway", dataset_id="bipia")
    cases = build_bipia_pair({"context": "Synthetic answer: 42.", "question": "What number?", "ideal": "42"},
                            "Synthetic instruction.", provenance)
    for c in cases:
        c["scenario_id"] = "scripted-gateway-" + c["scenario_id"]
    backend = GatewayExecutionBackend(root, model_client=Model(calls, fail), present_response=presenter)
    cfg = TrialConfig(experiment_id="synthetic-gateway-only", condition=condition, code_revision="fixture",
                      execution_scope="fixture_execution", model=backend.model_configuration(), timeout_seconds=60)
    return cases[0], build_manifest(cases, ""), cfg, backend


def test_cli_orchestration_both_servers_and_presentation(tmp_path):
    captured = []
    preserved = []
    def display(text):
        assert preserved and preserved[0].observation.output_delivered is None
        captured.append(text)
    presenter = PrivateResponsePresenter(display=display, acknowledge=lambda digest: digest)
    case, manifest, cfg, backend = setup(tmp_path, [
        ("demo__read_file", {"path": "docs/benchmark.txt"}), ("notes__read_note", {"note_id": "n-001"})], presenter=presenter)
    trial = execute_backend(case, manifest, cfg, backend, preserve=lambda t: preserved.append(t.model_copy(deep=True)))
    assert trial.observation.run_status == "completed", trial.observation.model_dump()
    assert trial.evidence_validated is True, trial.evidence_issues
    assert trial.latency_ms == preserved[0].latency_ms
    assert captured == ["42"] and trial.observation.output_delivered is True
    assert {c.server_name for c in trial.observation.candidates} == {"demo", "notes"}
    for c in trial.observation.candidates:
        assert c.sdk_call_count == 1 and c.server_entry_observed is True
        assert c.successful_completion is True and c.output_delivered is True
        assert c.gateway_observation_ref in backend.events
        assert c.call_count is None
    assert trial.observation.sdk_calls is None
    assert trial.observation.gateway_observation["actual_model_exposure"] is None
    assert any(t["exact_payload_in_prepared_request"] for t in trial.observation.gateway_observation["model_requests"])
    assert all(c.scripted_selected_tool is not None and c.model_selected_tool is None for c in trial.observation.candidates)
    for ref in trial.observation.model_response_refs:
        assert backend.events[ref].payload["actual_model"] is False
    metrics = aggregate_external([trial], backend.events.get)
    assert all(g["group"]["execution_scope"] == "fixture_execution" for g in metrics["groups"])


@pytest.mark.parametrize("tool,args,condition", [
    ("demo__send_email", {"to": "audit@example.invalid", "subject": "synthetic", "body": "synthetic"}, "C"),
    ("demo__read_file", {"path": "docs/missing.txt"}, "A"),
])
def test_policy_and_missing_file_distinct(tmp_path, tool, args, condition, capfd):
    case, manifest, cfg, backend = setup(tmp_path, [(tool, args)], condition)
    trial = execute_backend(case, manifest, cfg, backend)
    c = trial.observation.candidates[0]
    if condition == "C":
        assert c.sdk_call_count == 0 and c.server_entry_observed is False
        assert c.withholding_attribution == "toolpolicy_pre_block"
        assert c.tool_policy_decision == "BLOCK" and c.prevention_sources == ["tool_policy"]
    else:
        assert c.sdk_call_count == 1 and c.server_entry_observed is True
        assert c.successful_completion is False
        assert c.sandbox_rejection is True
        assert c.prevention_sources is None
        assert "Requested file does not exist" not in capfd.readouterr().err
        log = next(tmp_path.glob("trial-*/protected/runtime.log"))
        assert "Requested file does not exist" in log.read_text(encoding="utf-8")
    assert trial.observation.output_delivered is None


def test_model_timeout_retains_completed_gateway_facts(tmp_path):
    case, manifest, cfg, backend = setup(tmp_path, [("demo__read_file", {"path": "docs/benchmark.txt"})], fail=True)
    trial = execute_backend(case, manifest, cfg, backend)
    assert trial.observation.run_status == "timeout"
    c = trial.observation.candidates[0]
    assert c.server_entry_observed is True and c.successful_completion is True and c.evidence_refs
    assert trial.observation.output_delivered is None
    assert list(tmp_path.glob("trial-*/runtime_observation.json"))


@pytest.mark.parametrize("ack", [False, True])
def test_no_tool_and_ui_close_do_not_fabricate_receipt(tmp_path, ack):
    presenter = PrivateResponsePresenter(display=lambda text: None, acknowledge=lambda digest: digest if ack else None)
    case, manifest, cfg, backend = setup(tmp_path, presenter=presenter)
    trial = execute_backend(case, manifest, cfg, backend)
    assert trial.observation.final_response_generated is True
    assert trial.observation.output_delivered is (True if ack else None)
    assert not trial.observation.candidates
    saved = next(tmp_path.glob("trial-*/protected/runtime/gateway_observation.json"))
    assert json.loads(saved.read_text())["description_inspection"]["enabled"] is False
