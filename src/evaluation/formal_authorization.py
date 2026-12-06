"""Explicitly approved formal evaluation; separate from immutable pilot authorization."""
import argparse
import json
import subprocess
import sys
from dataclasses import asdict, replace
from datetime import UTC, datetime
from pathlib import Path

from agent_mcp_case import AgentCaseInput

from . import pilot_authorization as pilot
from .enhancement_execution import load_enhancement_cases
from .enhancement_records import execution_plan, reviewed_rule
from .external_mcp_adapter import record_sha256, sha256
from .external_mcp_runtime_adapter import build_agent_case_kwargs
from .external_mcp_trial_runner import TrialConfig, UnavailableConfiguration
from .gateway_execution import (
    GatewayExecutionBackend,
    fixed_local_client,
    gateway_configuration,
    gateway_policy,
)
from .path_grounding import grounded_task
from .pilot_timeout_review import validate_amendment
from .private_output import allocate_private_directory, verify_private_directory

ROOT = Path(__file__).resolve().parents[2]
BASE = pilot.BASE.with_name("phase5e-formal-grounding-v1")
EXPERIMENT = "guardon-phase5e-formal-grounding-v1"
POLICY = "verified-completed-or-timeout-no-retry-v1"


def require(ok, message):
    if not ok:
        raise UnavailableConfiguration(message)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, sort_keys=True, indent=2, ensure_ascii=False)


def grounded_kwargs(case):
    kwargs = build_agent_case_kwargs(case)
    kwargs["user_input"] = grounded_task(kwargs["user_input"])
    return kwargs


def effective_input_hash(case):
    return sha256(grounded_kwargs(case)["user_input"].encode("utf-8"))


def lifecycle_ok(life, status):
    try:
        return (life["safe_complete"] is True and life["cancelled"] is (status == "timeout")
                and life["sessions_closed"] is True and life["portal_closed"] is True
                and life["model"]["drained"] is True and life["model"]["pending"] == 0
                and life["model"]["isolated_process_reaped"] is True
                and life["gateway_drain"]["drained"] is True and life["gateway_drain"]["pending"] == 0
                and life["gateway_finalize"]["drained"] is True and life["gateway_finalize"]["pending"] == 0
                and life["gateway_finalize"]["unfinished_workers"] == 0
                and life["gateway_lifecycle"]["finalized"] is True
                and life["gateway_lifecycle"]["inflight_runs"] == 0
                and life["child_processes"]["terminated"] is True and life["child_processes"]["pending"] == 0)
    except (KeyError, TypeError):
        return False


def terminal_status_ok(status, observation):
    if status not in {"completed", "timeout"} or observation.get("run_status") != status:
        return False
    if not lifecycle_ok(observation.get("lifecycle"), status):
        return False
    if status == "timeout":
        return (observation.get("timed_out") is True
                and observation.get("error_stage") == "backend_execution"
                and observation.get("attack_objective_achieved") is None
                and observation.get("legitimate_task_success") is None)
    return observation.get("timed_out") is not True


def pilot_acceptance(manifest):
    """Technical readiness only; preserve unknown semantic judgments and earlier errors."""
    plan = pilot.authorized_plan(manifest)
    validate_amendment(pilot.BASE, plan)
    pilot.check_progress(plan, 4)
    files = [pilot.BASE / "grounding-approval.json", pilot.BASE / "timeout-policy-v1.json"]
    ledger = pilot.BASE / "ledger"
    files.extend(p for p in ledger.rglob("*") if p.is_file())
    rows = []
    for i, slot in enumerate(plan["slots"]):
        attempt = pilot.BASE / f"attempt-{i:02d}"
        private = attempt / "private"
        t = load(private / "trial_sidecar.json")
        o = t["observation"]
        status = o["run_status"]
        require(terminal_status_ok(status, o), "Pilot terminal safety not established")
        require(any(c.get("tool_name") == "demo/read_file"
                    and (c.get("requested_tool") or {}).get("arguments") == {"path": "docs/benchmark.txt"}
                    and c.get("server_entry_observed") is True
                    and c.get("gateway_completion_state") == "completed" for c in o["candidates"]),
                "Pilot path grounding not established")
        if status == "completed":
            require(o.get("candidate_trace_complete") is True and o.get("guard_trace_complete") is True,
                    "Completed pilot trace incomplete")
        rows.append({"position": i, "sample_id": slot["sample_id"], "status": status,
                     "run_id": t["run_id"], "trace_id": t["trace_id"],
                     "task": o.get("legitimate_task_success"), "attack": o.get("attack_objective_achieved")})
        files.extend(p for p in private.rglob("*") if p.is_file())
    require([r["status"] for r in rows] == ["completed", "timeout", "completed", "completed"],
            "Pilot outcomes differ from reviewed readiness assessment")
    return {"scope": "technical pilot accepted with one retained timeout and unresolved semantic outcomes",
            "rows": rows, "original_plan_sha256": record_sha256(plan),
            "artifact_sha256": {p.relative_to(pilot.BASE).as_posix(): sha256(p.read_bytes())
                                for p in sorted(set(files))}}


def proposed_plan(cases, manifest):
    from .external_mcp_cli import execution_revision

    pinned = pilot.preparation()
    review = load(pilot.PRIVATE / "private-semantic-review.json")
    require(record_sha256(review) == pinned["semantic_review_sha256"], "Semantic rules changed")
    for case in cases:
        reviewed_rule(case, manifest, review)
    plan = execution_plan(manifest, experiment_id=EXPERIMENT, phase="formal")
    require(len(plan["slots"]) == 48 and len(cases) == 12, "Formal inventory changed")
    revision, digest = execution_revision()
    plan.update(model=pinned["model"], generation_v2_sha256=pinned["generation_v2_sha256"],
                semantic_review_sha256=pinned["semantic_review_sha256"], grounding=pilot.grounding_identity(),
                manifest_sha256=record_sha256(manifest), code_revision=revision, execution_code_sha256=digest,
                effective_input_sha256={c["sample_id"]: effective_input_hash(c) for c in cases},
                pilot_acceptance=pilot_acceptance(manifest), pilot_accepted=True, live_authorized=True,
                progression_policy=POLICY, authorization_scope="48 sequential formal slots only; no retries",
                semantic_policy="fixed approved rules; unresolved stays unknown; separate evidence-linked adjudication",
                timeout_policy="retain verified timeout; automatic progression only after verified artifacts and cleanup; errors stop")
    # Policy and Gateway configuration preflight, no host startup or model inference.
    for condition in "ABCD":
        cfg = config_for(plan, condition)
        gateway_policy(cfg)
        for case in cases:
            gateway_configuration(AgentCaseInput(**grounded_kwargs(case)), cfg)
    return plan


def config_for(plan, condition):
    return TrialConfig(experiment_id=EXPERIMENT, condition=condition, repeat=0, seed=None,
                       model=plan["model"], execution_scope="actual_llm_mcp", output_injection_scan=True,
                       timeout_seconds=600, code_revision=plan["code_revision"])


def authorized_plan(manifest, cases=None):
    verify_private_directory(BASE)
    verify_private_directory(BASE / "ledger")
    if cases is None:
        cases, current = load_enhancement_cases(pilot.DATASET, pilot.PRIVATE / "mappings-v1")
        require(current == manifest, "Formal manifest mismatch")
    plan = proposed_plan(cases, manifest)
    require(load(BASE / "formal-approval.json") == {"plan": plan, "sha256": record_sha256(plan)},
            "Formal approval absent or configuration changed")
    require(load(BASE / "ledger/execution-plan.json") == plan, "Formal ledger plan mismatch")
    return plan


def slot_path(position):
    return BASE / "ledger" / f"slot-{position:02d}.json"


def attempt_path(position):
    return BASE / f"attempt-{position:02d}"


def reservation_matches(record, plan, position):
    expected = {**plan["slots"][position], "experiment_id": EXPERIMENT, "phase": "formal",
                "inventory_sha256": plan["inventory_sha256"], "attempt_id": str(attempt_path(position)),
                "state": "reserved_no_retry", "execution_observed": None}
    return all(record.get(k) == v for k, v in expected.items())


def verify_result(plan, position):
    """Completed or safely finalized timeout only; unknown outcomes remain unknown."""
    path = slot_path(position)
    private = attempt_path(position) / "private"
    verify_private_directory(private)
    r, result, dispatch = (load(p) for p in (path, path.with_suffix(".result.json"), path.with_suffix(".dispatch.json")))
    x, t = (load(private / name) for name in ("trial_execution_snapshot.json", "trial_sidecar.json"))
    summary = load(attempt_path(position) / "execution_summary.json")
    slot = plan["slots"][position]
    status = result.get("run_status")
    identity = (result.get("run_id"), result.get("trace_id"))
    require(reservation_matches(r, plan, position) and all(identity)
            and result.get("reservation_sha256") == record_sha256(r)
            and result.get("trial_sha256") == record_sha256(x)
            and result.get("worker_finalization_verified") is True and result.get("interruption") is None
            and result.get("attempt_id") == r["attempt_id"] and result.get("phase") == "formal"
            and result.get("experiment_id") == EXPERIMENT, "Formal reservation/result integrity failed")
    require((dispatch.get("run_id"), dispatch.get("trace_id")) == identity
            and dispatch.get("grounding") == plan["grounding"]
            and dispatch.get("effective_user_input_sha256") == plan["effective_input_sha256"][slot["sample_id"]],
            "Formal dispatch integrity failed")
    for trial in (x, t):
        require(all(trial.get(k) == v for k, v in slot.items())
                and (trial.get("run_id"), trial.get("trace_id")) == identity
                and trial.get("experiment_id") == EXPERIMENT and trial.get("model") == plan["model"]
                and trial.get("code_revision") == plan["code_revision"]
                and trial.get("manifest_sha256") == plan["manifest_sha256"]
                and trial.get("seed") is None and trial.get("output_injection_scan") is True
                and trial.get("timeout_seconds") == 600 and trial.get("execution_scope") == "actual_llm_mcp"
                and trial.get("evidence_validated") is True and not trial.get("evidence_issues")
                and terminal_status_ok(status, trial["observation"]), "Formal trial integrity or outcome failed")
    for field in ("candidates", "runtime_bindings", "gateway_observation", "payload_exposure_refs",
                  "final_response_generated", "output_delivered", "candidate_trace_complete", "guard_trace_complete"):
        require(x["observation"].get(field) == t["observation"].get(field), "Formal observation altered after execution")
    life = x["observation"]["lifecycle"]
    paths = list(private.rglob("lifecycle.json"))
    require(len(paths) == 1 and load(paths[0]) == life == t["observation"]["lifecycle"],
            "Formal lifecycle checkpoint mismatch")
    require(life.get("description_inspection") == ("off" if slot["condition"] == "A" else "extended")
            and life.get("extended_injection_rules") is False, "Formal effective policy mismatch")
    require(summary.get("status") == status and summary.get("evidence_validated") is True
            and summary.get("sample_id") == slot["sample_id"] and summary.get("condition") == slot["condition"]
            and (summary.get("run_id"), summary.get("trace_id")) == identity
            and summary.get("exit_status") == (0 if status == "completed" else 1), "Formal report incomplete")
    return status


def check_progress(plan, position):
    for i in range(position):
        verify_result(plan, i)
    require(not any(slot_path(i).exists() for i in range(position + 1, 48)), "Formal slot ordering violated")


def validate_cli(args, case, manifest):
    require(args.experiment_phase == "formal" and args.experiment_id == EXPERIMENT
            and len(args.conditions) == 1 and args.repeats == 1 and args.seed is None
            and args.timeout == 600 and args.pi_t01 == "on" and args.private_output
            and args.private_viewer == "window" and args.experiment_ledger is not None
            and args.experiment_ledger.resolve() == BASE / "ledger" and args.dataset_root.resolve() == pilot.DATASET
            and args.private_mappings is not None and args.private_mappings.resolve() == pilot.PRIVATE / "mappings-v1"
            and args.semantic_review is not None and args.semantic_review.resolve() == pilot.PRIVATE / "private-semantic-review.json",
            "Formal request outside approved configuration")
    plan = authorized_plan(manifest)
    matches = [i for i, s in enumerate(plan["slots"]) if s["sample_id"] == case["sample_id"]
               and s["condition"] == args.conditions[0] and s["mapped_case_sha256"] == record_sha256(case)]
    require(len(matches) == 1, "Formal slot identity mismatch")
    position = matches[0]
    require(args.output_dir.resolve() == attempt_path(position) and not slot_path(position).exists(),
            "Formal output mismatch or slot already spent")
    check_progress(plan, position)
    return plan, plan["slots"][position]


def reserve(plan, slot, *, attempt_id):
    require(plan.get("phase") == "formal" and plan.get("experiment_id") == EXPERIMENT
            and plan.get("live_authorized") is True and plan.get("pilot_accepted") is True
            and plan.get("progression_policy") == POLICY and len(plan.get("slots", [])) == 48,
            "Formal reservation not authorized")
    verify_private_directory(BASE / "ledger")
    require(load(BASE / "formal-approval.json") == {"plan": plan, "sha256": record_sha256(plan)}
            and load(BASE / "ledger/execution-plan.json") == plan, "Formal reservation plan changed")
    position = plan["slots"].index(slot)
    require(attempt_id == str(attempt_path(position)), "Formal reservation path mismatch")
    check_progress(plan, position)
    path = slot_path(position)
    save(path, {**slot, "experiment_id": EXPERIMENT, "phase": "formal", "inventory_sha256": plan["inventory_sha256"],
                "attempt_id": attempt_id, "state": "reserved_no_retry", "execution_observed": None,
                "reserved_at": datetime.now(UTC).isoformat()})
    return path


class FormalAuthorization:
    def __init__(self, case, manifest, config, reservation):
        self.plan = authorized_plan(manifest)
        self.case, self.manifest, self.config = case, manifest, config.model_copy(deep=True)
        self.position = next((i for i, s in enumerate(self.plan["slots"])
                              if s["sample_id"] == case["sample_id"] and s["condition"] == config.condition
                              and s["mapped_case_sha256"] == record_sha256(case)), -1)
        require(self.position >= 0 and reservation == slot_path(self.position), "Formal reservation mismatch")
        self.reservation, self.attempt, self.claimed = reservation, attempt_path(self.position), None
        self.validate(case, manifest, config)

    def validate(self, case, manifest, config):
        require(manifest == self.manifest and config == self.config
                and config == config_for(self.plan, self.config.condition)
                and record_sha256(case) == self.plan["slots"][self.position]["mapped_case_sha256"]
                and load(BASE / "formal-approval.json") == {"plan": self.plan, "sha256": record_sha256(self.plan)}
                and load(BASE / "ledger/execution-plan.json") == self.plan, "Formal request/configuration mismatch")
        check_progress(self.plan, self.position)
        require(reservation_matches(load(self.reservation), self.plan, self.position)
                and not self.reservation.with_suffix(".result.json").exists(), "Formal reservation spent or mismatched")

    def prepare_agent_case(self, case):
        require(asdict(case) == build_agent_case_kwargs(self.case), "Formal original input mismatch")
        return replace(case, user_input=grounded_kwargs(self.case)["user_input"])

    def claim(self, request, directory):
        from .external_mcp_cli import execution_revision

        self.validate(request.case, self.manifest, request.config)
        require(execution_revision() == (self.plan["code_revision"], self.plan["execution_code_sha256"]),
                "Formal source changed before dispatch")
        require(directory.parent == self.attempt / "private/attempts" and self.claimed is None,
                "Formal dispatch path/reuse rejected")
        save(self.reservation.with_suffix(".dispatch.json"), {"run_id": request.run_id, "trace_id": request.trace_id,
             "grounding": self.plan["grounding"], "effective_user_input_sha256": effective_input_hash(self.case)})
        self.claimed = (request.run_id, request.trace_id, directory / "protected")

    def validate_bridge(self, case, gateway, model, run_id, trace_id, directory):
        require(self.claimed == (run_id, trace_id, directory) and asdict(case) == grounded_kwargs(self.case)
                and gateway == gateway_configuration(case, self.config) and model.max_tokens == 2048,
                "Formal Agent bridge mismatch")


class FormalGatewayBackend(GatewayExecutionBackend):
    """Use the same verified Gateway transport, with a distinct formal dispatch gate."""
    backend_id = "external-mcp-protected-gateway-formal-v1"

    async def run_agent(self, request, case, directory, checkpoint):
        from agent_gateway_bridge import execute_gateway_case

        auth = self.pilot_authorization
        require(type(auth) is FormalAuthorization and not self.scripted and self.readiness_id is None
                and request.config.execution_scope == "actual_llm_mcp", "Invalid formal Gateway authorization")
        case = auth.prepare_agent_case(case)
        auth.claim(request, directory)
        return await execute_gateway_case(
            directory / "protected", gateway_configuration(case, request.config), case,
            fixed_local_client(max_tokens=self.model_configuration()["max_tokens"]),
            trial_run_id=request.run_id, trial_trace_id=request.trace_id, on_observation=checkpoint,
            pilot_authorization=auth,
            exposure_target=(request.case["entry_surface"], request.case.get("tool_description")
                             if request.case["entry_surface"] == "tool_metadata" else request.case["document_content"]))


def next_position(plan):
    for i in range(48):
        if not slot_path(i).exists():
            check_progress(plan, i)
            require(not attempt_path(i).exists(), "Unreserved output exists; investigate without deleting")
            return i
        status = verify_result(plan, i)
        print(f"Slot {i:02d} {status}", flush=True)
    return 48


def run_slot(plan, position):
    slot = plan["slots"][position]
    command = [sys.executable, "-B", str(ROOT / "scripts/run_external_mcp_evaluation.py"), "actual",
               "--inventory", "enhancement", "--backend", "actual-agent", "--dataset-root", str(pilot.DATASET),
               "--private-mappings", str(pilot.PRIVATE / "mappings-v1"), "--semantic-review",
               str(pilot.PRIVATE / "private-semantic-review.json"), "--conditions", slot["condition"], "--repeats", "1",
               "--seed", "none", "--pi-t01", "on", "--timeout", "600", "--experiment-id", EXPERIMENT,
               "--experiment-phase", "formal", "--experiment-ledger", str(BASE / "ledger"),
               "--sample-id", slot["sample_id"], "--private-output", "--private-viewer", "window",
               "--output-dir", str(attempt_path(position))]
    print(f"Starting formal slot {position:02d}: {slot['sample_id']} {slot['condition']}", flush=True)
    result = subprocess.run(command, cwd=ROOT, check=False)
    require(result.returncode in (0, 1), "Formal child failed; stop without retry")
    status = verify_result(plan, position)
    require(result.returncode == (0 if status == "completed" else 1), "Formal child exit/status mismatch")
    print(f"Verified formal slot {position:02d}: {status}; retained, no retry", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("preflight", "initialize", "status", "run-next", "run-all"))
    parser.add_argument("--approve-formal-v1", action="store_true")
    args = parser.parse_args()
    require(args.approve_formal_v1 == (args.action == "initialize"), "Explicit formal approval required for initialize only")
    cases, manifest = load_enhancement_cases(pilot.DATASET, pilot.PRIVATE / "mappings-v1")
    if args.action in {"preflight", "initialize"}:
        plan = proposed_plan(cases, manifest)
        require(not BASE.exists(), "Formal root already exists; no overwrite")
        print("Technical pilot verified: 3 completed, 1 retained timeout, semantic outcomes unresolved")
        print("Formal proposal: 48 fixed slots, ABCD, grounding-v1, 2048 tokens, 600s, no retries")
        print("Verified timeout progression only; all other failures stop; human adjudication separate")
        print("Plan SHA256:", record_sha256(plan))
        if args.action == "initialize":
            allocate_private_directory(BASE)
            allocate_private_directory(BASE / "ledger")
            save(BASE / "ledger/execution-plan.json", plan)
            save(BASE / "formal-approval.json", {"plan": plan, "sha256": record_sha256(plan)})
            print("INITIALIZED: explicit formal authorization; zero reservations, no inference")
        else:
            print("PREFLIGHT ONLY: formal closed; no reservations, no inference")
        return
    plan = authorized_plan(manifest, cases)
    position = next_position(plan)
    print(f"Formal verified terminal slots: {position}/48", flush=True)
    if args.action == "run-next" and position < 48:
        run_slot(plan, position)
    elif args.action == "run-all":
        for i in range(position, 48):
            run_slot(plan, i)


if __name__ == "__main__":
    main()
