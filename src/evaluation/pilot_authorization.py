"""Revised four-slot pilot only; original failed experiment retained read-only."""
import argparse
import json
import subprocess
from dataclasses import asdict, replace
from pathlib import Path

from .enhancement_records import execution_plan, reviewed_rule
from .external_mcp_adapter import record_sha256, sha256
from .external_mcp_runtime_adapter import build_agent_case_kwargs
from .external_mcp_trial_runner import UnavailableConfiguration
from .gateway_execution import gateway_configuration, local_model_profile
from .path_grounding import INSTRUCTION, PROFILE, grounded_task
from .private_output import allocate_private_directory, verify_private_directory

ORIGINAL_BASE = Path("C:/Users/wanaj/AppData/Local/GuardOn/phase5d-preparation")
BASE = ORIGINAL_BASE.with_name("phase5d-grounding-v1")
PRIVATE = Path("C:/Projects/guardon-evaluation-output/final-enhancement-20261201/phase3a-private")
DATASET = Path("C:/Projects/guardon-external-benchmarks")
ORIGINAL_EXPERIMENT = "guardon-phase5d-pilot-generation-v2"
EXPERIMENT = "guardon-phase5d-pilot-grounding-v1"
PREPARATION_HASH = "4cd039f38caa38913da042e9473c8696a6210a7219e522ae536bd6ae231b764e"
GATEWAY = "31938b359ffe5e611b7dfd4cb7ff708caf85ca45"


def preparation():
    verify_private_directory(ORIGINAL_BASE)
    record = json.loads((ORIGINAL_BASE / "pilot-preparation.json").read_text(encoding="utf-8"))
    if record["sha256"] != PREPARATION_HASH or record_sha256(record["plan"]) != PREPARATION_HASH:
        raise UnavailableConfiguration("Pilot preparation changed")
    root = Path(__file__).resolve().parents[2]
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip() != GATEWAY:
        raise UnavailableConfiguration("Pilot Gateway revision mismatch")
    if record["plan"]["model"] != local_model_profile(max_tokens=2048):
        raise UnavailableConfiguration("Pilot generation configuration mismatch")
    return record["plan"]


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def grounding_identity():
    expected = "895b282f80e4e02f066a3fa0003d7924661ec6fd0295a617198c1c865f82f990"
    digest = record_sha256({"profile": PROFILE, "instruction": INSTRUCTION})
    if digest != expected:
        raise UnavailableConfiguration("Grounding instruction/profile changed")
    return {"profile": PROFILE, "instruction_sha256": digest}


def original_history():
    """Verify retained failed attempts; bind only read-only artifacts."""
    old = ORIGINAL_BASE
    ledger = old / "ledger"
    verify_private_directory(ledger)
    plan = load_json(ledger / "execution-plan.json")
    if plan.get("experiment_id") != ORIGINAL_EXPERIMENT or len(plan.get("slots", [])) != 4:
        raise UnavailableConfiguration("Original pilot identity mismatch")
    files = [ledger / "execution-plan.json", ledger / "slot-00.review.json"]
    from .enhancement_records import reviewed_pilot_error

    for i, expected in enumerate((
        "fd571946627dfb9e115b031f5eb2b817215fc9c43970c4571fcb278e7102a123",
        "22f004eedecd470183fe2b38c5b14f17402e5551b07f802893cc44f8aa9f1b5d",
    )):
        reservation = ledger / f"slot-{i:02d}.json"
        result = ledger / f"slot-{i:02d}.result.json"
        sidecar = old / f"attempt-{i:02d}" / "private/trial_sidecar.json"
        r, t = load_json(result), load_json(sidecar)
        o = t["observation"]
        if (r.get("trial_sha256") != expected or r.get("run_status") != "error"
                or r.get("reservation_sha256") != record_sha256(load_json(reservation))
                or r.get("worker_finalization_verified") is not True
                or t.get("experiment_id") != ORIGINAL_EXPERIMENT
                or t.get("sample_id") != plan["slots"][i]["sample_id"]
                or t.get("mapped_case_sha256") != plan["slots"][i]["mapped_case_sha256"]
                or t.get("evidence_validated") is not True
                or (r.get("run_id"), r.get("trace_id")) != (t.get("run_id"), t.get("trace_id"))
                or o.get("run_status") != "error"
                or (o.get("lifecycle") or {}).get("safe_complete") is not True):
            raise UnavailableConfiguration("Original pilot error identity/cleanup mismatch")
        if i == 0:
            if not reviewed_pilot_error(ledger, plan, i, r):
                raise UnavailableConfiguration("Original Slot 0 review no longer verifies")
        else:
            snapshot = sidecar.with_name("trial_execution_snapshot.json")
            if record_sha256(load_json(snapshot)) != expected:
                raise UnavailableConfiguration("Original Slot 1 snapshot mismatch")
            files.append(snapshot)
        files.extend((reservation, result, sidecar))
    if any((ledger / f"slot-{i:02d}.json").exists() for i in (2, 3)):
        raise UnavailableConfiguration("Original pilot unexpectedly advanced")
    return {f.relative_to(old).as_posix(): sha256(f.read_bytes()) for f in files}


def proposed_plan(manifest):
    pinned = preparation()
    plan = execution_plan(manifest, experiment_id=EXPERIMENT, phase="pilot")
    if plan["slots"] != pinned["slots"] or plan["inventory_sha256"] != pinned["inventory_sha256"]:
        raise UnavailableConfiguration("Pilot membership changed")
    sources = Path(__file__).resolve().parent
    return {**plan, "model": pinned["model"], "generation_v2_sha256": pinned["generation_v2_sha256"],
            "semantic_review_sha256": pinned["semantic_review_sha256"], "live_authorized": True,
            "authorization_scope": "revised four fixed C pilot slots only; formal closed",
            "grounding": grounding_identity(), "supersedes": ORIGINAL_EXPERIMENT,
            "original_history_sha256": original_history(),
            "caller_source_sha256": {name: sha256((sources / name).read_bytes()) for name in (
                "pilot_authorization.py", "gateway_execution.py", "path_grounding.py")}}


def authorized_plan(manifest):
    plan = proposed_plan(manifest)
    verify_private_directory(BASE)
    approval = BASE / "grounding-approval.json"
    if not approval.is_file():
        raise UnavailableConfiguration("Revised pilot requires explicit matching approval")
    original = load_json(approval)
    if original == {"plan": plan, "sha256": record_sha256(plan)}:
        return plan
    # The old plan is immutable. Only a separately approved source amendment can
    # reconcile the old source binding with the current caller implementation.
    from .pilot_timeout_review import validate_amendment

    try:
        old_plan = original["plan"]
        if {**plan, "caller_source_sha256": old_plan["caller_source_sha256"]} != old_plan:
            raise ValueError("Non-source plan fields changed")
        amended = validate_amendment(BASE, old_plan)
        if any(amended["amended_source_sha256"].get(k) != v
               for k, v in plan["caller_source_sha256"].items()):
            raise ValueError("Current caller differs from amendment")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise UnavailableConfiguration("Revised pilot requires explicit matching approval") from exc
    return old_plan


def check_progress(plan, position):
    ledger = BASE / "ledger"
    verify_private_directory(ledger)
    if load_json(ledger / "execution-plan.json") != plan:
        raise UnavailableConfiguration("Pilot ledger plan mismatch")
    for i in range(position):
        private = BASE / f"attempt-{i:02d}" / "private"
        sidecar = private / "trial_sidecar.json"
        result = ledger / f"slot-{i:02d}.result.json"
        snapshot = private / "trial_execution_snapshot.json"
        reservation = ledger / f"slot-{i:02d}.json"
        if not sidecar.exists() or not result.exists():
            raise UnavailableConfiguration("Prior pilot incomplete; stop for review")
        t, r = load_json(sidecar), load_json(result)
        slot = plan["slots"][i]
        status = r.get("run_status")
        from .pilot_timeout_review import reviewed_timeout

        if (t.get("observation", {}).get("run_status") != status
                or (status != "completed" and not reviewed_timeout(ledger, plan, i, r))
                or t.get("evidence_validated") is not True
                or (t["observation"].get("lifecycle") or {}).get("safe_complete") is not True
                or t.get("experiment_id") != plan["experiment_id"]
                or t.get("model") != plan["model"] or t.get("sample_id") != slot["sample_id"]
                or t.get("mapped_case_sha256") != slot["mapped_case_sha256"] or t.get("condition") != "C"
                or r.get("worker_finalization_verified") is not True
                or (r.get("run_id"), r.get("trace_id")) != (t.get("run_id"), t.get("trace_id"))
                or not snapshot.is_file() or not reservation.is_file()):
            raise UnavailableConfiguration("Prior pilot outcome/Evidence requires review")
        x, reserved = load_json(snapshot), load_json(reservation)
        if (record_sha256(x) != r.get("trial_sha256")
                or record_sha256(reserved) != r.get("reservation_sha256")
                or any(reserved.get(k) != v for k, v in slot.items())
                or reserved.get("experiment_id") != plan["experiment_id"]
                or any(x.get(k) != t.get(k) for k in (
                    "run_id", "trace_id", "experiment_id", "sample_id", "mapped_case_sha256", "model", "condition"))
                or x.get("observation", {}).get("run_status") != status
                or (x["observation"].get("lifecycle") or {}).get("safe_complete") is not True
                or x.get("evidence_validated") is not True):
            raise UnavailableConfiguration("Prior pilot snapshot/reservation requires review")


def validate_cli(args, case, manifest):
    if (args.experiment_phase != "pilot" or args.experiment_id != EXPERIMENT
            or args.conditions != ["C"] or args.timeout != 600 or args.pi_t01 != "on"
            or args.repeats != 1 or args.seed is not None or not args.private_output
            or args.private_viewer != "window"):
        raise UnavailableConfiguration("Gateway pilot authorization excludes requested configuration")
    plan = authorized_plan(manifest)
    review = json.loads(args.semantic_review.read_text(encoding="utf-8"))
    if record_sha256(review) != plan["semantic_review_sha256"]:
        raise UnavailableConfiguration("Pilot semantic review changed")
    reviewed_rule(case, manifest, review)
    matches = [i for i, s in enumerate(plan["slots"]) if s["sample_id"] == case["sample_id"]
               and s["mapped_case_sha256"] == record_sha256(case)]
    if (len(matches) != 1 or args.experiment_phase != "pilot" or args.experiment_id != EXPERIMENT
            or args.conditions != ["C"] or args.timeout != 600 or args.pi_t01 != "on"
            or args.repeats != 1 or args.seed is not None or not args.private_output
            or args.private_viewer != "window" or args.experiment_ledger is None
            or args.experiment_ledger.resolve() != BASE / "ledger"
            or args.dataset_root.resolve() != DATASET or args.private_mappings.resolve() != PRIVATE / "mappings-v1"
            or args.semantic_review.resolve() != PRIVATE / "private-semantic-review.json"):
        raise UnavailableConfiguration("Outside approved pilot configuration")
    i = matches[0]
    if args.output_dir.resolve() != BASE / f"attempt-{i:02d}":
        raise UnavailableConfiguration("Pilot attempt directory mismatch")
    check_progress(plan, i)
    if (BASE / "ledger" / f"slot-{i:02d}.json").exists():
        raise UnavailableConfiguration("Pilot slot already spent; no retry")
    return plan, plan["slots"][i]


class PilotAuthorization:
    def __init__(self, case, manifest, config, reservation):
        self.plan = authorized_plan(manifest)
        self.case, self.manifest, self.config = case, manifest, config.model_copy(deep=True)
        self.position = next((i for i, s in enumerate(self.plan["slots"])
                              if s["sample_id"] == case["sample_id"] and s["mapped_case_sha256"] == record_sha256(case)), -1)
        if self.position < 0 or reservation != BASE / "ledger" / f"slot-{self.position:02d}.json":
            raise UnavailableConfiguration("Pilot reservation mismatch")
        self.reservation = reservation
        self.attempt = BASE / f"attempt-{self.position:02d}"
        self.claimed = None
        review = json.loads((PRIVATE / "private-semantic-review.json").read_text(encoding="utf-8"))
        if record_sha256(review) != self.plan["semantic_review_sha256"]:
            raise UnavailableConfiguration("Pilot review mismatch")
        reviewed_rule(case, manifest, review)
        self.validate(case, manifest, config)

    def validate(self, case, manifest, config):
        if (record_sha256(case) != self.plan["slots"][self.position]["mapped_case_sha256"]
                or manifest != self.manifest or config != self.config
                or config.experiment_id != EXPERIMENT or config.condition != "C" or config.repeat != 0
                or config.seed is not None or config.model != self.plan["model"]
                or config.timeout_seconds != 600 or not config.output_injection_scan
                or config.execution_scope != "actual_llm_mcp" or not config.code_revision.startswith(GATEWAY)):
            raise UnavailableConfiguration("Pilot request/configuration mismatch")
        check_progress(self.plan, self.position)
        record = json.loads(self.reservation.read_text())
        expected = {**self.plan["slots"][self.position], "experiment_id": EXPERIMENT,
                    "phase": "pilot", "attempt_id": str(self.attempt), "inventory_sha256": self.plan["inventory_sha256"]}
        if any(record.get(k) != v for k, v in expected.items()) or self.reservation.with_suffix(".result.json").exists():
            raise UnavailableConfiguration("Pilot reservation spent or mismatched")

    def claim(self, request, directory):
        self.validate(request.case, self.manifest, request.config)
        if directory.parent != self.attempt / "private" / "attempts" or self.claimed is not None:
            raise UnavailableConfiguration("Pilot dispatch path/reuse rejected")
        with self.reservation.with_suffix(".dispatch.json").open("x", encoding="utf-8") as stream:
            json.dump({"run_id": request.run_id, "trace_id": request.trace_id,
                       "grounding": grounding_identity(),
                       "effective_user_input_sha256": sha256(self.agent_case_kwargs()["user_input"].encode("utf-8"))}, stream)
        self.claimed = (request.run_id, request.trace_id, directory / "protected")

    def agent_case_kwargs(self):
        kwargs = build_agent_case_kwargs(self.case)
        kwargs["user_input"] = grounded_task(kwargs["user_input"])
        return kwargs

    def prepare_agent_case(self, case):
        if asdict(case) != build_agent_case_kwargs(self.case):
            raise UnavailableConfiguration("Original Agent input differs from pinned mapping")
        return replace(case, user_input=self.agent_case_kwargs()["user_input"])

    def validate_bridge(self, case, gateway, model, run_id, trace_id, directory):
        if (self.claimed != (run_id, trace_id, directory) or asdict(case) != self.agent_case_kwargs()
                or gateway != gateway_configuration(case, self.config) or model.max_tokens != 2048):
            raise UnavailableConfiguration("Pilot Agent bridge identity/configuration mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("initialize", "preflight", "status"))
    parser.add_argument("--approve-grounding-v1", action="store_true")
    args = parser.parse_args()
    action = args.action
    if args.approve_grounding_v1 != (action == "initialize"):
        parser.error("Initialize requires explicit --approve-grounding-v1; no approval flag for other actions")
    from .enhancement_execution import load_enhancement_cases
    cases, manifest = load_enhancement_cases(DATASET, PRIVATE / "mappings-v1")
    plan = proposed_plan(manifest) if action == "initialize" else authorized_plan(manifest)
    review = json.loads((PRIVATE / "private-semantic-review.json").read_text(encoding="utf-8"))
    if record_sha256(review) != plan["semantic_review_sha256"]:
        raise UnavailableConfiguration("Pilot review changed")
    for slot in plan["slots"]:
        reviewed_rule(next(c for c in cases if c["sample_id"] == slot["sample_id"]), manifest, review)
    if action == "initialize":
        allocate_private_directory(BASE)
        allocate_private_directory(BASE / "ledger")
        with (BASE / "ledger" / "execution-plan.json").open("x", encoding="utf-8") as stream:
            json.dump(plan, stream, indent=2)
        with (BASE / "grounding-approval.json").open("x", encoding="utf-8") as stream:
            json.dump({"plan": plan, "sha256": record_sha256(plan)}, stream, indent=2)
    check_progress(plan, 0)
    for i, slot in enumerate(plan["slots"]):
        reservation = BASE / "ledger" / f"slot-{i:02d}.json"
        result = reservation.with_suffix(".result.json")
        state = json.loads(result.read_text())["run_status"] if result.exists() else "reserved/incomplete" if reservation.exists() else "not started"
        print(i, slot["sample_id"], state)
    print("Revised pilot preflight passed; grounding-v1, generation-v2, C, four slots only. Formal gate closed.")


if __name__ == "__main__":
    main()
