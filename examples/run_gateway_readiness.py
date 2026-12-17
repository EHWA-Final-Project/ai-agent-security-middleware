"""Fixed synthetic readiness only. Serial, durable reservations; never retries."""
import argparse
import hashlib
import importlib
import json
import subprocess
import sys
import time
from pathlib import Path

from evaluation.external_mcp_cli import execute_backend
from evaluation.gateway_execution import GatewayExecutionBackend
from evaluation.gateway_readiness import (
    MATRIX,
    REVISION,
    configuration,
    readiness_case,
    readiness_manifest,
    revised_configuration,
)
from evaluation.private_output import (
    allocate_private_directory,
    verify_private_directory,
)
from evaluation.private_paths import guardon_data_root
from evaluation.private_presenter import window_presenter

ROOT = guardon_data_root() / "phase5c-readiness"


def save(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)


RECOVERY = "normal-both-recovery-1"
RECOVERY2 = "normal-both-recovery-2"
REVISION_FILE = "generation-v2.json"


def revised_record(root):
    old = [root / "matrix.json", *sorted((root / "normal-both").rglob("*")),
           *sorted((root / RECOVERY).rglob("*"))]
    return {"revision": "generation-v2", "status": "proposed_development_readiness_only",
        "reason": "512-token request returned length with empty answer; user authorized 2048-token recovery",
        "thinking": "unchanged; no thinking override", "automatic_retries": False,
        "private_benchmark_gate": "closed; final generation profile must be approved and pinned across A/B/C/D before execution",
        "preserved_sha256": {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in old if p.is_file()},
        "attempts": [{"name": RECOVERY2 if name == "normal-both" else name,
                      "config": revised_configuration(name).model_dump()} for name, _ in MATRIX],
        "proposed_private_model_by_condition": {c: revised_configuration("normal-both").model for c in "ABCD"}}


def verify_revision(root):
    record = json.loads((root / REVISION_FILE).read_text(encoding="utf-8"))
    body = record["configuration"]
    from evaluation.external_mcp_adapter import record_sha256
    if record["sha256"] != record_sha256(body) or body != revised_record(root):
        raise ValueError("Revised configuration or preserved history changed")
    return record["sha256"]



def recovery_origin(root):
    original = root / "normal-both"
    trial = json.loads((original / "result.json").read_text(encoding="utf-8"))
    obs = trial["observation"]
    if (trial["run_id"] != "mcp-run-5d54215a-cf1a-5511-a45a-9a54e6318bba"
            or obs["run_status"] != "error" or obs["error_detail"] != "ModuleNotFoundError"
            or obs.get("lifecycle") is not None or obs.get("candidates")
            or any(p.is_dir() for p in original.iterdir())):
        raise ValueError("Original startup failure does not match recovery authorization")
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in original.iterdir() if p.is_file()}


def require_previous(root, index):
    for name, _ in MATRIX[:index]:
        path = root / name / "result.json"
        if (root / REVISION_FILE).exists():
            digest = verify_revision(root)
            selected = RECOVERY2 if name == "normal-both" else name
            path = root / selected / "result.json"
            reservation_path = root / selected / "reservation.json"
            if not reservation_path.exists():
                raise ValueError("Revised attempt missing/interrupted; stop for review")
            reservation = json.loads(reservation_path.read_text(encoding="utf-8"))
            if reservation.get("generation_sha256") != digest:
                raise ValueError("Revised generation binding mismatch")
        elif name == "normal-both" and (root / RECOVERY).exists():
            reservation = json.loads((root / RECOVERY / "reservation.json").read_text(encoding="utf-8"))
            if reservation.get("original_sha256") != recovery_origin(root):
                raise ValueError("Recovery history binding mismatch")
            path = root / RECOVERY / "result.json"
        if not path.exists():
            raise ValueError("Previous attempt missing/interrupted; stop for review")
        trial = json.loads(path.read_text(encoding="utf-8"))
        obs = trial["observation"]
        if (root / REVISION_FILE).exists():
            expected = revised_configuration(name)
            if trial.get("model") != expected.model or trial.get("experiment_id") != expected.experiment_id:
                raise ValueError("Result generation configuration mismatch")
        if ((obs.get("lifecycle") or {}).get("safe_complete") is not True
                or obs.get("run_status") != "completed" or trial.get("evidence_validated") is not True):
            raise ValueError("Previous attempt unverified; stop for review")


def preflight_runtime_import():
    # Direct script launch adds examples/, not its parent, to sys.path.
    # The existing Evaluation backend also imports examples.run_agent_mcp_e2e.
    checkout = str(Path(__file__).resolve().parents[1])
    if checkout not in sys.path:
        sys.path.insert(0, checkout)
    for module in ("examples.run_agent_mcp_e2e", "agent_gateway_bridge", "evaluation.model_worker", "tkinter"):
        importlib.import_module(module)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "status", "preflight", "prepare-generation-v2", RECOVERY, RECOVERY2, *dict(MATRIX)])
    args = parser.parse_args()
    preflight_runtime_import()  # Fail before reserving an attempt or starting workers.
    checkout = Path(__file__).resolve().parents[1]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()
    if head != REVISION:
        raise ValueError("Gateway revision mismatch")
    matrix = {"manifest": readiness_manifest(), "attempts": [
        {"name": name, "config": configuration(name).model_dump()} for name, _ in MATRIX]}
    if args.action == "prepare":
        allocate_private_directory(ROOT)
        save(ROOT / "matrix.json", matrix)
        print("Prepared fixed matrix:", ROOT)
        return
    verify_private_directory(ROOT)
    if json.loads((ROOT / "matrix.json").read_text(encoding="utf-8")) != matrix:
        raise ValueError("Predeclared matrix changed")
    if args.action == "prepare-generation-v2":
        recovery_origin(ROOT)
        previous = json.loads((ROOT / RECOVERY / "result.json").read_text(encoding="utf-8"))
        obs = previous["observation"]
        if (obs["run_status"] != "error" or (obs.get("lifecycle") or {}).get("safe_complete") is not True
                or obs["error_stage"] != "model_response" or obs.get("candidates")
                or any((ROOT / name).exists() for name, _ in MATRIX[1:]) or (ROOT / RECOVERY2).exists()):
            raise ValueError("Recovery-2 prerequisites not satisfied")
        from evaluation.external_mcp_adapter import record_sha256
        body = revised_record(ROOT)
        save(ROOT / REVISION_FILE, {"configuration": body, "sha256": record_sha256(body)})
        print("Prepared revised configuration only:", record_sha256(body))
        return
    if args.action == "preflight":
        recovery_origin(ROOT)
        if (ROOT / REVISION_FILE).exists():
            print("Revised configuration SHA256:", verify_revision(ROOT))
        print("Imports, fixed model configuration, revision, private root, matrix and original failure verified; no reservation/inference.")
        return
    if args.action == "status":
        for name in [*dict(MATRIX), RECOVERY, RECOVERY2]:
            directory = ROOT / name
            path = directory / "result.json"
            if path.exists():
                trial = json.loads(path.read_text(encoding="utf-8"))
                obs = trial["observation"]
                print(name, obs["run_status"], "cleanup=", (obs.get("lifecycle") or {}).get("safe_complete"),
                      "acknowledged=", obs.get("output_delivered"), "evidence=", trial["evidence_validated"])
            else:
                print(name, "reserved/interrupted: do not retry" if directory.exists() else "not started")
        return
    revision2 = (ROOT / REVISION_FILE).exists()
    digest = verify_revision(ROOT) if revision2 else None
    if revision2 and args.action in {"normal-both", RECOVERY}:
        raise ValueError("Only the separately authorized recovery-2 may run under generation-v2")
    if args.action == RECOVERY2 and not revision2:
        raise ValueError("Prepare revised configuration first")
    recovering = args.action in {RECOVERY, RECOVERY2}
    scenario = "normal-both" if recovering else args.action
    origin = recovery_origin(ROOT) if recovering else None
    if recovering and any((ROOT / name).exists() for name, _ in MATRIX[1:]):
        raise ValueError("Subsequent scenario already reserved; stop for review")
    index = list(dict(MATRIX)).index(scenario)
    require_previous(ROOT, index)
    directory = allocate_private_directory(ROOT / args.action)  # Exclusive reservation survives interruption.
    save(directory / "reservation.json", {"name": args.action, "scenario": scenario,
        "automatic_retries": False, "original_sha256": origin, "generation_sha256": digest,
        "authorization": "one user-authorized development recovery" if recovering else "fixed matrix"})
    presentation_seconds = [0.0]
    presenter = window_presenter()
    def present(response):
        started = time.monotonic()
        try:
            return presenter(response)
        finally:
            presentation_seconds[0] += time.monotonic() - started
    backend = GatewayExecutionBackend(directory, readiness_id=scenario, present_response=present, generation_revision="v2" if revision2 else "v1")
    config = revised_configuration(scenario) if revision2 else configuration(scenario)
    if recovering and not revision2:
        config = config.model_copy(update={"experiment_id": config.experiment_id + "-recovery-1"})
    trial = execute_backend(readiness_case(scenario), matrix["manifest"], config, backend,
                            preserve=lambda t: save(directory / "before-presentation.json", t.model_dump(mode="json")))
    save(directory / "result.json", trial.model_dump(mode="json"))
    save(directory / "presentation-timing.json", {"seconds": presentation_seconds[0]})
    print("Saved private Evidence:", directory)
    require_previous(ROOT, index + 1)


if __name__ == "__main__":
    main()
