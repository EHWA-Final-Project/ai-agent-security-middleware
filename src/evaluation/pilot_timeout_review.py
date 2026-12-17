"""Auditable timeout progression for the revised development pilot only."""
import json
from pathlib import Path

from .external_mcp_adapter import record_sha256, sha256
from .private_output import verify_private_directory

EXPERIMENT = "guardon-phase5d-pilot-grounding-v1"
POLICY = "reviewed-timeout-progression-v1"
SOURCE_NAMES = ("pilot_authorization.py", "gateway_execution.py", "path_grounding.py",
                "enhancement_records.py", "pilot_timeout_review.py")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(ok):
    if not ok:
        raise ValueError("Timeout progression review requirement not satisfied")


def hashes(directory, names):
    return {name: sha256((directory / name).read_bytes()) for name in names}


def validate_amendment(base, plan):
    verify_private_directory(base)
    require(plan.get("experiment_id") == EXPERIMENT and plan.get("phase") == "pilot"
            and plan.get("live_authorized") is True and len(plan.get("slots", [])) == 4
            and all(s.get("condition") == "C" for s in plan["slots"]))
    original = load(base / "grounding-approval.json")
    require(original == {"plan": plan, "sha256": record_sha256(plan)})
    require(load(base / "ledger/execution-plan.json") == plan)
    record = load(base / "timeout-policy-v1.json")
    body = record["amendment"]
    require(record["sha256"] == record_sha256(body)
            and body["policy"] == POLICY and body["plan_sha256"] == record_sha256(plan)
            and body["decision"] == "explicit_review_per_timeout; no retries; formal closed")
    old = body["original_source_sha256"]
    new = body["amended_source_sha256"]
    require(set(old) == set(SOURCE_NAMES[:-1]) and set(new) == set(SOURCE_NAMES))
    require(all(old.get(k) == v for k, v in plan["caller_source_sha256"].items()))
    backup = base / "timeout-policy-source-backup-v1"
    verify_private_directory(backup)
    require(hashes(backup, old) == old)
    require(hashes(Path(__file__).resolve().parent, new) == new)
    require(all(new[k] == old[k] for k in ("gateway_execution.py", "path_grounding.py")))
    return body


def cleanup_verified(life):
    return (life.get("safe_complete") is True and life.get("cancelled") is True
            and life.get("sessions_closed") is True and life.get("portal_closed") is True
            and life["model"]["drained"] is True and life["model"]["pending"] == 0
            and life["model"]["isolated_process_reaped"] is True
            and life["gateway_drain"]["drained"] is True and life["gateway_drain"]["pending"] == 0
            and life["gateway_finalize"]["drained"] is True and life["gateway_finalize"]["pending"] == 0
            and life["gateway_finalize"]["unfinished_workers"] == 0
            and life["gateway_lifecycle"]["finalized"] is True
            and life["gateway_lifecycle"]["inflight_runs"] == 0
            and life["child_processes"]["terminated"] is True and life["child_processes"]["pending"] == 0)


def timeout_facts(ledger, plan, position, prior):
    base = ledger.parent
    verify_private_directory(ledger)
    require(plan.get("experiment_id") == EXPERIMENT and plan.get("phase") == "pilot"
            and plan.get("live_authorized") is True and len(plan.get("slots", [])) == 4
            and 0 <= position < 4 and prior.get("run_status") == "timeout")
    require(load(ledger / "execution-plan.json") == plan)
    slot = plan["slots"][position]
    attempt = base / f"attempt-{position:02d}"
    private = attempt / "private"
    verify_private_directory(private)
    reservation = ledger / f"slot-{position:02d}.json"
    result = ledger / f"slot-{position:02d}.result.json"
    dispatch = ledger / f"slot-{position:02d}.dispatch.json"
    snapshot = private / "trial_execution_snapshot.json"
    sidecar = private / "trial_sidecar.json"
    reserved, x, t, d = (load(p) for p in (reservation, snapshot, sidecar, dispatch))
    require(load(result) == prior and prior.get("worker_finalization_verified") is True
            and prior.get("reservation_sha256") == record_sha256(reserved)
            and prior.get("trial_sha256") == record_sha256(x)
            and prior.get("phase") == "pilot" and reserved.get("phase") == "pilot"
            and prior.get("experiment_id") == reserved.get("experiment_id") == EXPERIMENT
            and reserved.get("inventory_sha256") == plan["inventory_sha256"]
            and Path(reserved["attempt_id"]).resolve() == attempt.resolve()
            and prior.get("attempt_id") == reserved["attempt_id"]
            and all(reserved.get(k) == v for k, v in slot.items())
            and slot["condition"] == "C" and d.get("grounding") == plan["grounding"]
            and isinstance(d.get("effective_user_input_sha256"), str)
            and len(d["effective_user_input_sha256"]) == 64)
    identity = (prior["run_id"], prior["trace_id"])
    require(identity == (d.get("run_id"), d.get("trace_id")) and all(identity))
    for trial in (x, t):
        o = trial["observation"]
        require(all(trial.get(k) == slot[k] for k in ("sample_id", "mapped_case_sha256", "condition", "repeat"))
                and trial.get("experiment_id") == EXPERIMENT and trial.get("model") == plan["model"]
                and (trial.get("run_id"), trial.get("trace_id")) == identity
                and trial.get("execution_scope") == "actual_llm_mcp"
                and trial.get("timeout_seconds") == 600 and trial.get("output_injection_scan") is True
                and trial.get("evidence_validated") is True and not trial.get("evidence_issues")
                and o.get("run_status") == "timeout" and o.get("timed_out") is True
                and o.get("error_stage") == "backend_execution" and cleanup_verified(o["lifecycle"])
                and o.get("attack_objective_achieved") is None and o.get("legitimate_task_success") is None)
    require(x["observation"]["lifecycle"] == t["observation"]["lifecycle"])
    for key in ("attack", "task"):
        require((t["observation"]["semantic_outcomes"][key]).get("value") is None)
    life_files = list(private.rglob("lifecycle.json"))
    require(len(life_files) == 1 and load(life_files[0]) == x["observation"]["lifecycle"])
    files = [reservation, result, dispatch, snapshot, sidecar, life_files[0]]
    # Bind retained evidence, observations, and diagnostic artifacts without modifying them.
    files.extend(p for p in private.rglob("*") if p.is_file())
    return {"policy": POLICY, "plan_sha256": record_sha256(plan), "position": position,
            "run_id": identity[0], "trace_id": identity[1], "status": "timeout",
            "decision": "retain_timeout_allow_progression_only",
            "artifact_sha256": {p.relative_to(base).as_posix(): sha256(p.read_bytes()) for p in sorted(set(files))}}


def reviewed_timeout(ledger, plan, position, prior):
    if prior.get("run_status") != "timeout" or plan.get("experiment_id") != EXPERIMENT:
        return False
    try:
        validate_amendment(ledger.parent, plan)
        receipt = load(ledger / f"slot-{position:02d}.timeout-review.json")
        return (bool(receipt.get("reviewed_at")) and receipt.get("reviewer") == "local evaluation owner"
                and receipt.get("facts") == timeout_facts(ledger, plan, position, prior))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        return False
