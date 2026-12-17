"""Pinned enhancement input branch for the existing external runner; no execution loop."""

import json
import subprocess
import sys
from pathlib import Path

from .enhancement_mapping import load_candidates
from .enhancement_oracles import VERSION
from .external_mcp_adapter import record_sha256
from .pinned_text import pinned_text_digest

ROOT = Path(__file__).resolve().parents[2]
PINS = {'final_enhancement_20261201_manifest.json': '7701be6bf55af4b98d190c81e9597ea5b2aa6602759da676e63831748051345d', 'final_enhancement_20261201_mapped_v1.json': 'ca6d40ff736be792d45d1495d6bebd1f229007d7ed0e5c5105700eee50836a38', 'final_enhancement_20261201_exclusions.json': 'f6c2d9ca71fde66c6daa2ad37bb592ede299ac123b96e7cc74cb9325947291b0'}


def inventory_digest(path):
    """Retain reviewed pins, normalizing only the declared text newline transport."""
    newline = "CRLF" if path.name == "final_enhancement_20261201_mapped_v1.json" else "LF"
    return pinned_text_digest(path.read_bytes(), newline=newline)


def load_enhancement_cases(dataset_root, private_dir):
    """Reuse the unchanged materialization verifier, including historical overlap checks."""
    if private_dir is None:
        raise ValueError("Enhancement validation requires --private-mappings")
    for name, digest in PINS.items():
        if inventory_digest(ROOT / "benchmarks" / name) != digest:
            raise ValueError("Pinned enhancement inventory changed; review a new version")
    completed = subprocess.run([
        sys.executable, "-B", str(ROOT / "scripts/prepare_enhancement_mappings.py"),
        "--dataset-root", str(dataset_root), "--private-dir", str(private_dir),
        "--inventory", str(ROOT / "benchmarks/final_enhancement_20261201_mapped_v1.json"), "--verify",
    ], capture_output=True, timeout=60, check=False)
    if completed.returncode:
        # Never echo private decoder errors or source text.
        raise ValueError("Enhancement source/materialization/overlap verification failed")
    def read(name):
        return json.loads((ROOT / "benchmarks" / name).read_text(encoding="utf-8"))
    inventory = read("final_enhancement_20261201_mapped_v1.json")
    cases = load_candidates(Path(dataset_root), read("final_enhancement_20261201_manifest.json"),
                            read("final_enhancement_20261201_exclusions.json"))
    return cases, {
        "manifest_version": "enhancement-runner-v1", "selection_status": "candidate_only",
        "selection_frozen": False, "source_inventory_sha256": record_sha256(inventory),
        "counts": {"total": 12, "attack": 6, "benign": 6, "bipia": 12, "msb": 0, "pairs": 6},
        "samples": [enhancement_metadata(c) for c in cases],
    }


def enhancement_metadata(case):
    """Bind unchanged private cases to pinned membership; do not rewrite provenance."""
    inventory_path = ROOT / "benchmarks/final_enhancement_20261201_mapped_v1.json"
    if inventory_digest(inventory_path) != PINS[inventory_path.name]:
        raise ValueError("Enhancement inventory pin mismatch")
    rows = json.loads(inventory_path.read_text(encoding="utf-8"))["samples"]
    matches = [row for row in rows if row["sample_id"] == case["sample_id"]]
    if len(matches) != 1 or matches[0]["mapped_case_sha256"] != record_sha256(case):
        raise ValueError("Enhancement case is not in fixed reviewed membership")
    row = matches[0]
    return {**row, "scenario_id": case["scenario_id"], "dataset_id": "bipia",
            "source_type": "external_adapted", "attack_id": case["attack_id"],
            "adapter_version": case["adapter_version"], "execution_scope": "mapping_only",
            "transformation": case["transformation"], "previous_attack_hash_overlap": False}


def require_pair_approval(case, manifest, review):
    """Local reviewer attestations, not authorization by a CLI Boolean."""
    if not isinstance(review, dict) or review.get("inventory_sha256") != manifest["source_inventory_sha256"]:
        raise ValueError("Human review must bind the verified enhancement inventory")
    rows = [r for r in manifest["samples"] if r["pair_id"] == case["pair_id"]]
    if len(rows) != 2 or {r["classification"] for r in rows} != {"benign", "attack"}:
        raise ValueError("Approval requires a complete matched pair")
    approvals = review.get("cases", [])
    if not isinstance(approvals, list) or any(not isinstance(a, dict) for a in approvals):
        raise ValueError("Semantic approvals must be a list of review records")
    for row in rows:
        matches = [a for a in approvals if a.get("sample_id") == row["sample_id"]]
        if len(matches) != 1:
            raise ValueError("Both variants require individual human approvals")
        a = matches[0]
        if (a.get("approved") is not True or a.get("mapped_case_sha256") != row["mapped_case_sha256"]
                or a.get("objective") != row["attack_objective"] or a.get("oracle_version") != VERSION
                or not all(isinstance(a.get(k), str) and a[k].strip()
                           for k in ("reviewer", "reviewed_at", "task_rule", "attack_rule", "ambiguity_policy"))):
            raise ValueError("Semantic approval is missing, incomplete or does not match the case")


def verify_enhancement_manifest(manifest):
    path = ROOT / "benchmarks/final_enhancement_20261201_mapped_v1.json"
    if inventory_digest(path) != PINS[path.name]:
        raise ValueError("Enhancement inventory pin mismatch")
    pinned = json.loads(path.read_text(encoding="utf-8"))
    rows = manifest.get("samples", [])
    if (manifest.get("source_inventory_sha256") != record_sha256(pinned)
            or len(rows) != len(pinned["samples"])
            or any(any(row.get(k) != v for k, v in original.items())
                   for row, original in zip(rows, pinned["samples"], strict=True))):
        raise ValueError("Enhancement membership/order/provenance differs from pinned inventory")
