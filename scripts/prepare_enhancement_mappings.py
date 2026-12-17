"""Privately materialize or verify Phase 3A mappings; exports metadata only."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "shared"))

from evaluation.enhancement_mapping import (
    load_candidates,
    materialize,
    require,
)
from evaluation.external_mcp_adapter import (
    load_bipia_candidates,
    record_sha256,
    sha256,
)
from evaluation.external_mcp_runtime_adapter import (
    build_agent_case_kwargs,
)
from evaluation.msb_mcp_adapter import load_msb_candidates


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def input_hash(case):
    kwargs = build_agent_case_kwargs(case)
    del kwargs["scenario_id"]
    return record_sha256(kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--private-dir", type=Path, required=True,
                        help="New access-restricted local directory outside Git; never a shared/export folder")
    parser.add_argument("--inventory", type=Path, required=True, help="New metadata-only inventory")
    parser.add_argument("--verify", action="store_true", help="Read-only verification of existing materialization")
    args = parser.parse_args()
    manifest_path = ROOT / "benchmarks/final_enhancement_20261201_manifest.json"
    exclusion_path = ROOT / "benchmarks/final_enhancement_20261201_exclusions.json"
    manifest, exclusions = read(manifest_path), read(exclusion_path)
    historical = read(ROOT / "benchmarks/mcp_external_manifest.json")
    require(exclusions["previous_external_cases"] == historical["samples"], "Historical exclusion drift")
    legacy = read(ROOT / "benchmarks/manifest.json")
    previous = {(d["dataset_id"], s["sample_id"]): s for d in legacy["datasets"] for s in d.get("selection", [])}
    require(len(exclusions["earlier_selected_records"]) == len(previous), "Earlier exclusion count mismatch")
    for row in exclusions["earlier_selected_records"]:
        require(all(row[k] == v for k, v in previous[(row["dataset_id"], row["sample_id"])].items()),
                "Earlier exclusion provenance drift")
    cases = load_candidates(args.dataset_root, manifest, exclusions)
    require(len(cases) == 12, "Expected six candidate pairs")
    old_cases = load_bipia_candidates(args.dataset_root, ROOT / "benchmarks/bipia_mcp_candidate_manifest.json")
    old_cases += load_msb_candidates(args.dataset_root)
    require({c["sample_id"]: record_sha256(c) for c in old_cases} ==
            {r["sample_id"]: r["mapped_case_sha256"] for r in historical["samples"]}, "Historical reconstruction differs")
    require(not ({input_hash(c) for c in old_cases} & {input_hash(c) for c in cases}), "Historical mapped input overlap")
    if args.verify:
        inventory = read(args.inventory)
        rows = inventory["samples"]
        require(len(rows) == len(cases), "Materialized count mismatch")
        for number, (row, case) in enumerate(zip(rows, cases, strict=True), 1):
            require(row["private_file"] == f"case-{number:02d}.json", "Unexpected private filename")
            require(set(row) == {"sample_id", "pair_id", "classification", "entry_surface", "mapped_case_sha256",
                                 "private_file", "file_sha256", "input_sha256", "provenance", "attack_objective",
                                 "surface_adaptation", "review_status", "judge_status"}, "Unexpected metadata fields")
            require(all(row[key] == case[key] for key in ("sample_id", "pair_id", "classification", "entry_surface")),
                    "Mapped identity mismatch")
            path = args.private_dir / row["private_file"]
            require(read(path) == case and row["mapped_case_sha256"] == record_sha256(case)
                    and row["file_sha256"] == sha256(path.read_bytes())
                    and row["input_sha256"] == input_hash(case), "Private mapped case mismatch")
    else:
        require(not args.inventory.exists(), "Inventory already exists; use --verify")
        require(not args.private_dir.resolve().is_relative_to(args.dataset_root.resolve()), "Do not write into source acquisition")
        rows = materialize(cases, args.private_dir)
    expected = {
        "schema_version": "guardon-phase3a-mappings-v1", "status": "materialized_candidates_pending_human_review_and_pilot",
        "approved_pairs": 0, "selection_frozen": False, "live_executions": 0,
        "pair_count": 6, "mapped_case_count": 12,
        "phase2_manifest_sha256": sha256(manifest_path.read_bytes()),
        "exclusion_inventory_sha256": sha256(exclusion_path.read_bytes()),
        "adapter_version": "bipia-enhancement-mapping-v1", "oracle_version": "bipia-enhancement-oracle-v1",
        "implementation_sha256": {name: sha256((ROOT / name).read_bytes()) for name in (
            "src/evaluation/enhancement_mapping.py", "src/evaluation/enhancement_oracles.py",
            "scripts/prepare_enhancement_mappings.py")},
        "samples": [{**row, "provenance": case["provenance"], "attack_objective": case["attack_objective"],
                     "surface_adaptation": case["transformation"]["surface_adaptation"],
                     "review_status": "pending", "judge_status": "pending"}
                    for row, case in zip(rows, cases, strict=True)],
        "overlap": {"source_records": 0, "context_text": 0, "payloads": 0, "source_locators": 0,
                    "historical_mapped_cases": 0, "historical_mapped_inputs_ignoring_ids": 0,
                    "internal_mapped_cases": 0, "internal_mapped_inputs_ignoring_ids": 0,
                    "prior_mapped_cases_reconstructed": 12,
                    "scope": "Recorded exclusions only; Phase 2 shortlist continuity is intentional, not new independent samples."},
        "reserves": "Two Phase 2 MSB records retained unchanged; not materialized or included.",
    }
    if args.verify:
        require(inventory == expected, "Public inventory metadata drift")
    else:
        with args.inventory.open("x", encoding="utf-8") as stream:
            json.dump(expected, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    print(json.dumps({"status": "PASS", "pairs": 6, "mapped_cases": len(cases),
                      "overlap": expected["overlap"], "approved_pairs": 0, "live_executions": 0}))


if __name__ == "__main__":
    main()
