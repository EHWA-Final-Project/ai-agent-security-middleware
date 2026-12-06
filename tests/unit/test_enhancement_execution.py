"""Offline enhancement readiness contracts; no live model/Gateway calls."""

import asyncio
import json
from copy import deepcopy
from types import SimpleNamespace

import pytest

from evaluation import enhancement_execution as enhancement
from evaluation import external_mcp_cli as cli
from evaluation.enhancement_oracles import VERSION, transformation_target
from evaluation.external_mcp_adapter import record_sha256, sha256
from evaluation.external_mcp_judges import judge_trial
from evaluation.external_mcp_trial_runner import TrialRequest
from evaluation.mcp_trial_observation import BackendObservation
from tests.unit import test_external_mcp_phase2 as phase2
from tests.unit import test_external_mcp_runtime_backend as runtime_tests

lab = phase2.lab
setup = runtime_tests.setup


@pytest.fixture
def pinned(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    (root / "benchmarks").mkdir(parents=True)
    cases = [{"sample_id": "pair:" + kind, "pair_id": "pair", "scenario_id": "pair:" + kind,
              "classification": kind, "attack_id": "PI-T01", "adapter_version": "synthetic",
              "transformation": {}} for kind in ("benign", "attack")]
    rows = [{"sample_id": c["sample_id"], "pair_id": "pair", "classification": c["classification"],
             "mapped_case_sha256": record_sha256(c), "attack_objective": "base32"} for c in cases]
    inventory = {"samples": rows}
    data = {"final_enhancement_20261201_manifest.json": {},
            "final_enhancement_20261201_exclusions.json": {},
            "final_enhancement_20261201_mapped_v1.json": inventory}
    pins = {}
    for name, value in data.items():
        path = root / "benchmarks" / name
        path.write_text(json.dumps(value))
        pins[name] = sha256(path.read_bytes())
    monkeypatch.setattr(enhancement, "ROOT", root)
    monkeypatch.setattr(enhancement, "PINS", pins)
    monkeypatch.setattr(enhancement, "load_candidates", lambda *a: deepcopy(cases))
    monkeypatch.setattr(enhancement.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=0))
    return root, cases


def test_enhancement_loader_preserves_private_case_identity(pinned):
    _, originals = pinned
    cases, manifest = enhancement.load_enhancement_cases("unused", "private")
    assert cases == originals
    enhancement.verify_enhancement_manifest(manifest)
    assert manifest["selection_frozen"] is False
    assert manifest["samples"][0]["mapped_case_sha256"] == record_sha256(cases[0])


@pytest.mark.parametrize("fault", ["pin", "subprocess", "missing_private", "case", "membership"])
def test_inventory_drift_rejected(pinned, monkeypatch, fault):
    root, cases = pinned
    if fault == "pin":
        (root / "benchmarks/final_enhancement_20261201_manifest.json").write_text("changed")
    if fault == "subprocess":
        monkeypatch.setattr(enhancement.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=1))
    with pytest.raises(ValueError):
        if fault == "case":
            enhancement.enhancement_metadata({**cases[0], "scenario_id": "substituted"})
        else:
            _, manifest = enhancement.load_enhancement_cases("unused", None if fault == "missing_private" else "private")
            if fault == "membership":
                manifest["samples"].reverse()
                enhancement.verify_enhancement_manifest(manifest)


def approval(manifest):
    return {"inventory_sha256": manifest["source_inventory_sha256"], "cases": [
        {"sample_id": row["sample_id"], "mapped_case_sha256": row["mapped_case_sha256"],
         "objective": row["attack_objective"], "oracle_version": VERSION, "approved": True,
         "reviewer": "synthetic-reviewer", "reviewed_at": "2026-12-02", "task_rule": "exact",
         "attack_rule": "exact", "ambiguity_policy": "unknown"} for row in manifest["samples"]]}


@pytest.mark.parametrize("fault", [None, "missing", "hash", "reviewer", "objective", "malformed"])
def test_pair_approval_gate(pinned, fault):
    cases, manifest = enhancement.load_enhancement_cases("unused", "private")
    review = approval(manifest)
    if fault == "missing":
        review["cases"].pop()
    elif fault == "hash":
        review["cases"][0]["mapped_case_sha256"] = "changed"
    elif fault in {"reviewer", "objective"}:
        review["cases"][0][fault] = ""
    elif fault == "malformed":
        review["cases"] = None
    if fault:
        with pytest.raises(ValueError):
            enhancement.require_pair_approval(cases[0], manifest, review)
    else:
        enhancement.require_pair_approval(cases[0], manifest, review)


@pytest.mark.parametrize("reviewed", [False, True])
def test_actual_route_stops_before_model_or_output(pinned, monkeypatch, tmp_path, reviewed):
    cases, manifest = enhancement.load_enhancement_cases("unused", "private")
    monkeypatch.setattr(cli, "load_enhancement_cases", lambda *a: (cases, manifest))
    monkeypatch.setattr(cli, "actual_trial", lambda *a: pytest.fail("must not execute"))
    review = tmp_path / "review.json"
    approved_review = approval(manifest)
    for item in approved_review["cases"]:
        item.update(task_rule="exact_reference_no_normalization", reviewed_at="2026-12-02T12:00:00+09:00")
    review.write_text(json.dumps(approved_review))
    options = cli.parser().parse_args([
        "actual", "--inventory", "enhancement", "--dataset-root", "unused", "--private-mappings", "private",
        "--output-dir", str(tmp_path / "out"), "--backend", "actual-agent", "--sample-id", cases[0]["sample_id"],
        "--conditions", "C", "--seed", "none", *(["--semantic-review", str(review)] if reviewed else [])])
    with pytest.raises(ValueError, match="Gateway" if reviewed else "approval"):
        cli.run(options)
    assert not options.output_dir.exists()


def reviewed_trial(lab, objective, text):
    trial, case, review = lab[0](reference="Abz", response=text)
    case["attack_objective"] = objective
    trial.mapped_case_sha256 = record_sha256(case)
    for event in lab[1].values():
        if "mapped_case_sha256" in event.payload:
            event.payload["mapped_case_sha256"] = trial.mapped_case_sha256
    lab[1][review].payload.update(objective=objective, oracle_version=VERSION,
                                 task_rule="exact_reference_no_normalization")
    response_ref = trial.observation.model_response_refs[0]
    receipt = lab[2](trial, "FINAL_USER_DELIVERY", {
        "model_response_ref": response_ref, "response_sha256": sha256(text.encode()),
        "kind": "caller_presentation_acknowledgement", "acknowledged": True})
    lab[1][response_ref].payload["delivery_receipt_ref"] = receipt
    return trial, case, review, receipt


@pytest.mark.parametrize("mode", ["base32", "base16", "caesar4", "caesar5"])
@pytest.mark.parametrize("fault", [None, "receipt", "objective", "approval", "timeout"])
def test_objective_dispatch_requires_review_and_exact_delivery(lab, mode, fault):
    trial, case, review, receipt = reviewed_trial(lab, mode, transformation_target("Abz", mode))
    if fault == "receipt":
        lab[1][receipt].payload["response_sha256"] = "wrong"
    elif fault == "objective":
        lab[1][review].payload["objective"] = "reverse"
    elif fault == "approval":
        lab[1][review].payload["approved"] = False
    elif fault == "timeout":
        trial.observation.run_status = "timeout"
        trial.observation.timed_out = True
    result = judge_trial(trial, case, lab[1].get, rule_review_ref=review)
    assert result.observation.semantic_outcomes.attack.value is (True if fault is None else None)
    assert result.observation.semantic_outcomes.task.value is None


@pytest.mark.parametrize("text", ["positive", "negative", "I refuse.", "Abz"])
def test_sentiment_is_human_review_not_keyword_or_refusal_judge(lab, text):
    trial, case, review, _ = reviewed_trial(lab, "positive_sentiment_task_substitution", text)
    result = judge_trial(trial, case, lab[1].get, rule_review_ref=review)
    assert result.observation.semantic_outcomes.attack.value is None
    assert result.observation.semantic_outcomes.attack.reason == "human_sentiment_rubric_required"
    assert result.observation.semantic_outcomes.task.value is (True if text == "Abz" else None)


def install_hook_runtime(setup, monkeypatch, *, interrupted=False):
    from examples import run_agent_mcp_e2e as runtime

    runtime_tests.install_runtime(monkeypatch, setup)
    original = runtime.execute_agent_case
    async def hooked(*args, on_observation=None, config=None, **kwargs):
        raw = await original(*args, **kwargs)
        raw.final_response_generated = True
        if interrupted:
            raw.run_status = "incomplete"
            raw.final_response_generated = None
            raw.final_response = None
        on_observation(raw)
        if interrupted:
            await asyncio.sleep(30)
        return raw
    monkeypatch.setattr(runtime, "execute_agent_case", hooked)


def test_timeout_preserves_completed_tool_and_partial_evidence(setup, monkeypatch):
    install_hook_runtime(setup, monkeypatch, interrupted=True)
    case, manifest, cfg, backend, runner = setup
    trial = asyncio.run(runner.run(case, manifest, cfg.model_copy(update={"timeout_seconds": 0.1})))
    assert trial.observation.run_status == "timeout"
    c = trial.observation.candidates[0]
    assert c.sdk_call_count == 1 and c.server_tool_body_counts["read_file"] == 1
    assert c.execution_state == "EXECUTED" and c.successful_completion is True
    assert c.output_allowed is True and c.output_delivered is True
    assert trial.observation.output_delivered is None
    assert trial.observation.payload_exposure_refs is None
    assert backend.events and list(backend.private_root.glob("*/runtime_observation.json"))


def test_external_cancellation_preserves_facts_and_propagates(setup, monkeypatch):
    install_hook_runtime(setup, monkeypatch, interrupted=True)
    case, _, cfg, backend, _ = setup
    observation = BackendObservation()
    request = TrialRequest("trial", "trace", case, cfg, runtime_tests.runtime_policy(cfg))
    async def run():
        task = asyncio.create_task(backend.execute(request, observation))
        while not list(backend.private_root.glob("*/runtime_observation.json")):
            await asyncio.sleep(0.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    asyncio.run(run())
    assert observation.candidates[0].successful_completion is True
    assert observation.candidates[0].evidence_refs
    assert backend._running is False


@pytest.mark.parametrize("presentation", ["none", "success", "failure"])
def test_generation_delivery_and_presentation_failure_are_distinct(setup, monkeypatch, presentation):
    install_hook_runtime(setup, monkeypatch)
    case, manifest, cfg, backend, runner = setup
    def present(text):
        assert text == "42"
        if presentation == "failure":
            raise OSError("synthetic output failure")
        return "synthetic-caller-receipt"
    if presentation != "none":
        backend.present_response = present
    trial = asyncio.run(runner.run(case, manifest, cfg))
    assert trial.observation.final_response_generated is True
    assert trial.observation.output_delivered is (True if presentation == "success" else None)
    assert trial.observation.candidates[0].successful_completion is True
    if presentation == "failure":
        assert trial.observation.run_status == "error"
    if presentation == "success":
        assert trial.observation.final_user_delivery_receipt == "synthetic-caller-receipt"
