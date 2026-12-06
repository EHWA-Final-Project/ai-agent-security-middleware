"""Offline formal progression tests; no actual model, subprocess, or private benchmark."""
from copy import deepcopy
from types import SimpleNamespace

import pytest

from evaluation import formal_authorization as formal
from evaluation.external_mcp_trial_runner import UnavailableConfiguration


def life(cancelled=False):
    return {"safe_complete": True, "cancelled": cancelled, "sessions_closed": True, "portal_closed": True,
            "model": {"drained": True, "pending": 0, "isolated_process_reaped": True},
            "gateway_drain": {"drained": True, "pending": 0},
            "gateway_finalize": {"drained": True, "pending": 0, "unfinished_workers": 0},
            "gateway_lifecycle": {"finalized": True, "inflight_runs": 0},
            "child_processes": {"terminated": True, "pending": 0},
            "description_inspection": "off", "extended_injection_rules": False}


def observation(status):
    return {"run_status": status, "timed_out": status == "timeout", "lifecycle": life(status == "timeout"),
            "error_stage": "backend_execution" if status == "timeout" else None,
            "attack_objective_achieved": None, "legitimate_task_success": None}


@pytest.mark.parametrize("status", ["completed", "timeout"])
def test_terminal_verified(status):
    assert formal.terminal_status_ok(status, observation(status))


@pytest.mark.parametrize("status", ["error", "incomplete", "cancelled"])
def test_other_failures_stop(status):
    assert not formal.terminal_status_ok(status, observation(status))


def test_timeout_unknown_and_cleanup_required():
    o = observation("timeout")
    o["attack_objective_achieved"] = False
    assert not formal.terminal_status_ok("timeout", o)
    o = observation("timeout")
    o["lifecycle"]["gateway_finalize"]["unfinished_workers"] = 1
    assert not formal.terminal_status_ok("timeout", o)


@pytest.fixture
def formal_plan(tmp_path, monkeypatch):
    monkeypatch.setattr(formal, "BASE", tmp_path)
    monkeypatch.setattr(formal, "verify_private_directory", lambda p: None)
    (tmp_path / "ledger").mkdir()
    slots = [{"sample_id": f"sample-{i}", "condition": "A", "repeat": 0, "mapped_case_sha256": str(i)} for i in range(48)]
    plan = {"phase": "formal", "experiment_id": formal.EXPERIMENT, "live_authorized": True,
            "pilot_accepted": True, "progression_policy": formal.POLICY, "slots": slots,
            "inventory_sha256": "inventory", "model": {"name": "synthetic"}, "code_revision": "revision",
            "manifest_sha256": "manifest", "grounding": {"profile": "test"},
            "effective_input_sha256": {s["sample_id"]: "hash" for s in slots}}
    formal.save(tmp_path / "ledger/execution-plan.json", plan)
    formal.save(tmp_path / "formal-approval.json", {"plan": plan, "sha256": formal.record_sha256(plan)})
    return plan


def make_result(plan, status):
    slot = plan["slots"][0]
    p = formal.reserve(plan, slot, attempt_id=str(formal.attempt_path(0)))
    private = formal.attempt_path(0) / "private"
    private.mkdir(parents=True)
    identity = {"run_id": "run", "trace_id": "trace"}
    formal.save(p.with_suffix(".dispatch.json"), {**identity, "grounding": plan["grounding"],
                "effective_user_input_sha256": "hash"})
    trial = {**slot, **identity, "experiment_id": formal.EXPERIMENT, "model": plan["model"],
             "code_revision": plan["code_revision"], "manifest_sha256": plan["manifest_sha256"],
             "seed": None, "output_injection_scan": True, "timeout_seconds": 600,
             "execution_scope": "actual_llm_mcp", "evidence_validated": True, "evidence_issues": [],
             "observation": observation(status)}
    formal.save(private / "trial_execution_snapshot.json", trial)
    formal.save(private / "trial_sidecar.json", trial)
    formal.save(private / "lifecycle.json", trial["observation"]["lifecycle"])
    formal.save(p.with_suffix(".result.json"), {**identity, "phase": "formal", "experiment_id": formal.EXPERIMENT,
                "attempt_id": str(formal.attempt_path(0)), "reservation_sha256": formal.record_sha256(formal.load(p)),
                "trial_sha256": formal.record_sha256(trial), "worker_finalization_verified": True,
                "interruption": None, "run_status": status})
    formal.save(formal.attempt_path(0) / "execution_summary.json", {**identity, "status": status,
                "sample_id": slot["sample_id"], "condition": slot["condition"], "evidence_validated": True,
                "exit_status": 0 if status == "completed" else 1})
    return private


@pytest.mark.parametrize("status", ["completed", "timeout"])
def test_verified_progression_and_duplicate(formal_plan, status):
    plan = formal_plan
    make_result(plan, status)
    assert formal.verify_result(plan, 0) == status
    with pytest.raises(FileExistsError):
        formal.reserve(plan, plan["slots"][0], attempt_id=str(formal.attempt_path(0)))
    assert formal.reserve(plan, plan["slots"][1], attempt_id=str(formal.attempt_path(1))).is_file()


def test_tampered_snapshot_stops(formal_plan):
    plan = formal_plan
    private = make_result(plan, "completed")
    path = private / "trial_execution_snapshot.json"
    path.write_text('{"altered":true}', encoding="utf-8")
    with pytest.raises(UnavailableConfiguration):
        formal.reserve(plan, plan["slots"][1], attempt_id=str(formal.attempt_path(1)))
    assert not formal.slot_path(1).exists()


def test_missing_prior_stops(formal_plan):
    with pytest.raises(OSError):
        formal.reserve(formal_plan, formal_plan["slots"][1], attempt_id=str(formal.attempt_path(1)))
    assert not formal.slot_path(1).exists()


def test_unapproved_and_changed_plan_stop(formal_plan):
    bad = deepcopy(formal_plan)
    bad["live_authorized"] = False
    with pytest.raises(UnavailableConfiguration):
        formal.reserve(bad, bad["slots"][0], attempt_id=str(formal.attempt_path(0)))
    (formal.BASE / "formal-approval.json").unlink()
    with pytest.raises(OSError):
        formal.reserve(formal_plan, formal_plan["slots"][0], attempt_id=str(formal.attempt_path(0)))
    assert not formal.slot_path(0).exists()


def test_pilot_request_not_formal():
    with pytest.raises(UnavailableConfiguration):
        formal.validate_cli(SimpleNamespace(experiment_phase="pilot"), {}, {})
