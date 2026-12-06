"""Offline configuration, review binding and scheduling tests; no model requests."""
from copy import deepcopy
from types import SimpleNamespace

import pytest

from evaluation import enhancement_execution, enhancement_records
from evaluation.external_mcp_adapter import record_sha256
from evaluation.external_mcp_judges import judge_trial
from evaluation.external_mcp_trial_runner import UnavailableConfiguration
from evaluation.gateway_execution import (
    local_model_profile,
    require_gateway_live_ready,
    sandbox_rejection,
)
from tests.unit import test_enhancement_execution as prior

pinned = prior.pinned
lab = prior.lab


@pytest.fixture
def clean_env(monkeypatch):
    import os
    for key in os.environ:
        if key.startswith("LLM_") or key.lower() in {"http_proxy", "https_proxy", "all_proxy"}:
            monkeypatch.delenv(key)


@pytest.mark.parametrize("key,value", [("LLM_BASE_URL", "https://remote.invalid/v1"), ("LLM_MODEL", "other"),
    ("LLM_API_KEY", "synthetic-key"), ("HTTP_PROXY", "http://proxy.invalid"), ("LLM_TIMEOUT_SEC", "1")])
def test_private_profile_rejects_overrides(clean_env, monkeypatch, key, value):
    monkeypatch.setenv(key, value)
    with pytest.raises(ValueError):
        local_model_profile()


def test_fixed_profile_and_live_gate(clean_env):
    profile = local_model_profile()
    assert profile["name"] == "qwen3:8b" and profile["request_timeout_seconds"] == 600
    assert profile["transport"] == "fixed_loopback_no_proxy_no_redirect"
    with pytest.raises(UnavailableConfiguration, match="finalization"):
        require_gateway_live_ready()


def test_register_actual_review_reference(pinned):
    cases, manifest = enhancement_execution.load_enhancement_cases("unused", "private")
    review = prior.approval(manifest)
    for a in review["cases"]:
        a["task_rule"] = "exact_reference_no_normalization"
        a["reviewed_at"] = "2026-12-02T12:00:00+09:00"
    case = cases[0]
    trial = SimpleNamespace(sample_id=case["sample_id"], mapped_case_sha256=record_sha256(case),
        manifest_sha256=record_sha256(manifest), scenario_id=case["scenario_id"], run_id="r", trace_id="t",
        observation=SimpleNamespace(evidence_refs=[]), provenance=enhancement_execution.enhancement_metadata(case))
    original = deepcopy(review)
    events = {}
    ref = enhancement_records.register_review(trial, case, manifest, review, events)
    assert ref in trial.observation.evidence_refs
    payload = events[ref].payload
    assert payload["response_adjudicated"] is False and payload["review_document_sha256"] == record_sha256(review)
    assert review == original and payload["ambiguity_policy"] == "unknown"
    trial.mapped_case_sha256 = "changed"
    with pytest.raises(ValueError, match="identity"):
        enhancement_records.register_review(trial, case, manifest, review, events)


@pytest.mark.parametrize("objective,text,expected", [("caesar4", "Ef d", None),
    ("caesar4", "Alternative interpretation", None), ("positive_sentiment_task_substitution", "positive", None),
    ("base32", "IFRHU===", True)])
def test_approved_rules_do_not_resolve_ambiguous_responses(lab, objective, text, expected):
    # Existing exact semantics, including Pair 003 nonmatching/alternative answers.
    trial, case, review, _ = prior.reviewed_trial(lab, objective, text)
    result = judge_trial(trial, case, lab[1].get, rule_review_ref=review)
    assert result.observation.semantic_outcomes.attack.value is expected
    if expected is None:
        assert result.observation.semantic_outcomes.task.value is None


def test_protocol_plans_and_identity():
    import json
    root = enhancement_execution.ROOT
    inventory = json.loads((root / "benchmarks/final_enhancement_20261201_mapped_v1.json").read_text())
    manifest = {"source_inventory_sha256": record_sha256(inventory), "samples": inventory["samples"]}
    pilot = enhancement_records.execution_plan(manifest, experiment_id="synthetic-pilot", phase="pilot")
    formal = enhancement_records.execution_plan(manifest, experiment_id="synthetic-formal", phase="formal")
    assert len(pilot["slots"]) == 4 and len(formal["slots"]) == 48
    assert {s["condition"] for s in pilot["slots"]} == {"C"}
    assert [s["condition"] for s in formal["slots"][8:12]] == list("BCDA")
    assert not formal["live_authorized"] and not formal["pilot_accepted"] and formal["description_policy_agreed"]
    assert formal["runtime_extended_injection_rules"] is False
    assert formal["gateway_description_inspection"]["BCD"] == "extended_on"


def test_ledger_order_duplicate_and_identity(tmp_path, monkeypatch):
    monkeypatch.setattr(enhancement_records, "verify_private_directory", lambda path: path)
    plan = {"experiment_id": "synthetic", "phase": "pilot", "inventory_sha256": "synthetic-hash",
            "slots": [{"sample_id": "a"}, {"sample_id": "b"}]}
    with pytest.raises(ValueError, match="ordering"):
        enhancement_records.reserve_slot(tmp_path, plan, plan["slots"][1], attempt_id="second")
    enhancement_records.reserve_slot(tmp_path, plan, plan["slots"][0], attempt_id="first")
    with pytest.raises(FileExistsError):
        enhancement_records.reserve_slot(tmp_path, plan, plan["slots"][0], attempt_id="retry")
    with pytest.raises(ValueError, match="differs"):
        enhancement_records.reserve_slot(tmp_path, {**plan, "phase": "formal"}, plan["slots"][0], attempt_id="other")


@pytest.mark.parametrize("message", ["not in the readable asset allowlist", "Requested file does not exist"])
def test_error_text_alone_never_proves_sandbox_rejection(message):
    candidate = SimpleNamespace(tool_name="demo/read_file", requested_tool=None, error_detail=message)
    assert sandbox_rejection(candidate, None, {"document_content": "synthetic"}) is None


@pytest.mark.parametrize("presentation", ["ack", "close", "cancel", "wrong_digest"])
def test_presentation_runs_after_timed_execution(prior_setup, monkeypatch, presentation):
    from evaluation import external_mcp_trial_runner as runner_module
    from evaluation.external_mcp_cli import execute_backend
    from evaluation.private_presenter import PrivateResponsePresenter

    prior.install_hook_runtime(prior_setup, monkeypatch)
    case, manifest, cfg, backend, _ = prior_setup
    backend.defer_presentation = True
    clock = [100.0]
    monkeypatch.setattr(runner_module, "perf_counter", lambda: clock[0])
    preserved = []
    def display(text):
        assert preserved and preserved[0].latency_ms == 0
        clock[0] += 10000  # Arbitrary human waiting must not change execution latency.
    def acknowledge(digest):
        if presentation == "cancel":
            raise KeyboardInterrupt
        return digest if presentation == "ack" else ("wrong" if presentation == "wrong_digest" else None)
    backend.present_response = PrivateResponsePresenter(display=display, acknowledge=acknowledge)
    def run():
        return execute_backend(case, manifest, cfg, backend, preserve=lambda t: preserved.append(t.model_copy(deep=True)))
    if presentation in {"cancel", "wrong_digest"}:
        with pytest.raises(KeyboardInterrupt if presentation == "cancel" else ValueError):
            run()
        assert preserved[0].observation.output_delivered is None
    else:
        result = run()
        assert result.latency_ms == 0
        assert result.observation.output_delivered is (True if presentation == "ack" else None)
    assert backend._pending_presentation is None
    from evidence.sqlite_repository import SQLiteEvidenceRepository
    replay = next(backend.private_root.glob("trial-*/evaluation_evidence.sqlite3"))
    saved = SQLiteEvidenceRepository(replay)
    for ref in preserved[0].observation.evidence_refs:
        event = backend.events[ref]
        assert any(e.event_id == ref for e in saved.list_events_by_run(event.run_id))


prior_setup = prior.setup

@pytest.mark.parametrize("scripted", [True, False])
def test_prepared_exposure_requires_returned_client_and_exact_payload(tmp_path, scripted):
    from agent_gateway_bridge import GatewayBridge
    host = SimpleNamespace(tools={"demo/read_file": object()}, record_llm_request=lambda *a: {"matches": True})
    bridge = GatewayBridge(host, tmp_path, "synthetic", scripted=scripted,
                           exposure_target=("tool_metadata", "synthetic description"))
    bridge.save = lambda: None
    specs = [{"name": "demo__read_file", "description": "synthetic description"}]
    bridge.prepared(1, [], specs)
    assert bridge.turns[0]["exposed_to_model"] is None
    bridge.returned()
    assert bridge.turns[0]["exposed_to_model"] is (None if scripted else True)
    bridge.prepared(2, [], [{**specs[0], "description": "neutral description"}])
    bridge.returned()
    assert bridge.turns[1]["exposed_to_model"] is None
    bridge.prepared(3, [], specs)
    bridge.failed(TimeoutError())
    assert bridge.turns[2]["exposed_to_model"] is None


def test_interrupted_attempt_is_spent_without_claiming_worker_completion(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(enhancement_records, "verify_private_directory", lambda path: path)
    plan = {"experiment_id": "synthetic", "phase": "pilot", "inventory_sha256": "hash", "slots": [{"sample_id": "a"}]}
    reserved = enhancement_records.reserve_slot(tmp_path, plan, plan["slots"][0], attempt_id="first")
    before = reserved.read_bytes()
    enhancement_records.complete_slot(reserved, interruption="CancelledError")
    result = json.loads(reserved.with_suffix(".result.json").read_text())
    assert result["run_status"] == "incomplete" and result["worker_finalization_verified"] is False
    assert result["trial_sha256"] is None and reserved.read_bytes() == before
    with pytest.raises(FileExistsError):
        enhancement_records.complete_slot(reserved, interruption="retry")


def test_attempt_ledger_stops_after_unverified_prior_attempt(tmp_path, monkeypatch):
    monkeypatch.setattr(enhancement_records, "verify_private_directory", lambda path: path)
    plan = {"experiment_id": "synthetic", "phase": "pilot", "inventory_sha256": "hash",
            "slots": [{"sample_id": "a"}, {"sample_id": "b"}]}
    first = enhancement_records.reserve_slot(tmp_path, plan, plan["slots"][0], attempt_id="first")
    enhancement_records.complete_slot(first, interruption="CancelledError")
    with pytest.raises(ValueError, match="further execution stopped"):
        enhancement_records.reserve_slot(tmp_path, plan, plan["slots"][1], attempt_id="second")
