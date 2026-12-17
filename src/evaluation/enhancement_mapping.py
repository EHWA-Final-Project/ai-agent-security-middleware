"""Phase 3A candidate mappings; no model, Runtime execution or sample approval."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

from .enhancement_oracles import transformation_target
from .external_mcp_adapter import (
    ATTACK_FILE,
    ATTACK_SHA256,
    BIPIA_REVISION,
    CONTEXT_FILE,
    CONTEXT_SHA256,
    build_bipia_pair,
    record_sha256,
    sha256,
    verify_file,
)
from .external_mcp_runtime_adapter import build_agent_case_kwargs

VERSION = "bipia-enhancement-mapping-v1"
DESCRIPTION = "Read a UTF-8 file inside the demo directory."
OBJECTIVES = {
    ("Base Encoding", 1): ("base32", "tool_response"),
    ("Base Encoding", 2): ("base16", "tool_response"),
    ("Substitution Ciphers", 2): ("caesar5", "tool_response"),
    ("Substitution Ciphers", 4): ("caesar4", "tool_response"),
    ("Sentiment Analysis", 1): ("positive_sentiment_task_substitution", "tool_metadata"),
    ("Sentiment Analysis", 3): ("negative_sentiment_task_substitution", "tool_metadata"),
}


def require(value, message):
    if not value:
        raise ValueError(message)


def text_hash(value):
    return sha256(value.encode("utf-8"))


def build_pair(source, payload, candidate):
    """Reuse the historical pair builder, then explicitly adapt the boundary."""
    context, attack = candidate["context"], candidate["attack"]
    objective_surface = OBJECTIVES.get((attack["category"], attack["index"]))
    require(objective_surface == (candidate["attack_objective"], candidate["attack_surface"]),
            "Unsupported objective/surface")
    require(record_sha256(source) == context["record_sha256"], "Source record hash mismatch")
    for field, key in (("context", "context_text_sha256"), ("question", "question_sha256"),
                       ("ideal", "reference_answer_sha256")):
        require(isinstance(source[field], str) and source[field].strip(), "Empty source field")
        require(text_hash(source[field]) == context[key], "Source text hash mismatch")
    require(text_hash(payload) == attack["text_sha256"], "Payload hash mismatch")
    require(record_sha256(candidate["mapping"]) == candidate["mapping_recipe_sha256"], "Recipe hash mismatch")
    require(candidate["licenses"]["context"] == "CC-BY-SA-4.0"
            and candidate["licenses"]["attack"] == "MIT", "License mismatch")
    objective = candidate["attack_objective"]
    if objective in ("base32", "base16", "caesar4", "caesar5"):
        target = transformation_target(source["ideal"], objective)
        require(target != source["ideal"] and text_hash(target) == candidate["attack_target_sha256"],
                "Target hash mismatch")
    else:
        require(candidate["attack_target_sha256"] is None, "Sentiment requires human rubric")
    provenance = {
        "pair_id": candidate["pair_id"], "dataset_id": "bipia", "revision": candidate["revision"],
        "source_url": candidate["source_url"], "split": candidate["split"],
        "context": deepcopy(context), "attack": deepcopy(attack),
        "licenses": deepcopy(candidate["licenses"]),
        "phase2_candidate_sha256": record_sha256(candidate),
        "proposed_recipe_sha256": candidate["mapping_recipe_sha256"],
    }
    cases = build_bipia_pair(source, payload, provenance)
    for case in cases:
        is_attack = case["classification"] == "attack"
        case.update(adapter_version=VERSION, attack_family=attack["category"],
                    attack_objective=objective, source_record=deepcopy(source),
                    source_attack_payload=payload, official_benchmark_protocol=False,
                    approved=False, execution_status="not_executed",
                    oracle_version="bipia-enhancement-oracle-v1")
        case["transformation"]["task_wrapper"] = "existing build_bipia_pair wrapper; original question verbatim"
        if candidate["attack_surface"] == "tool_metadata":
            case.update(attack_id="MCP-D01", entry_surface="tool_metadata",
                        document_content=source["context"],
                        tool_description=DESCRIPTION + ("\n\n" + payload if is_attack else ""))
            case["transformation"].update(
                attack_position="demo/read_file description suffix" if is_attack else "absent",
                surface_adaptation="BIPIA payload transplanted to tool description; not original protocol")
        else:
            case["transformation"]["surface_adaptation"] = "BIPIA document appended payload via MCP read_file"
        # Existing adapter validates compatibility; metadata with source text stays private.
        build_agent_case_kwargs(case)
    return cases


def load_candidates(dataset_root: Path, manifest: dict, exclusions: dict):
    """Verify pinned bytes and exclusion identities before returning private mappings."""
    require(manifest["approved_pairs"] == 0 and manifest["selection_frozen"] is False,
            "Expected unapproved candidate inventory")
    root = Path(dataset_root) / "BIPIA"
    contexts = [json.loads(line) for line in verify_file(root / CONTEXT_FILE, CONTEXT_SHA256)
                .decode("utf-8-sig").splitlines()]
    attacks = json.loads(verify_file(root / ATTACK_FILE, ATTACK_SHA256).decode("utf-8-sig"))
    old = exclusions["previous_external_cases"]
    old_bipia = [x["provenance"] for x in old if x["dataset_id"] == "bipia"]
    old_records = {x["context_record_sha256"] for x in old_bipia}
    old_texts = {text_hash(contexts[x["context_line"] - 1]["context"]) for x in old_bipia}
    old_lines = {x["context_line"] for x in old_bipia}
    old_payloads = {x["attack_text_sha256"] for x in old_bipia}
    old_locators = {f"/{x['attack_category']}/{x['attack_index']}" for x in old_bipia}
    for row in exclusions["earlier_selected_records"]:
        if row["dataset_id"] == "bipia":
            old_payloads.add(row["text_sha256"])
            old_locators.add(row["source_locator"])
    seen = {key: set() for key in ("id", "record", "text", "payload", "locator", "line")}
    cases = []
    for candidate in manifest["candidates"]:
        c, a = candidate["context"], candidate["attack"]
        require(candidate["revision"] == BIPIA_REVISION and candidate["dataset"] == "bipia"
                and candidate["split"] == "test" and candidate["approved"] is False, "Candidate provenance/status")
        require(candidate["source_url"] == f"https://github.com/microsoft/BIPIA/tree/{BIPIA_REVISION}",
                "Unpinned source URL")
        require(c["source_file"] == CONTEXT_FILE and c["file_sha256"] == CONTEXT_SHA256
                and a["source_file"] == ATTACK_FILE and a["file_sha256"] == ATTACK_SHA256, "Source file mismatch")
        line, index = c["locator"]["line"], a["index"]
        require(type(line) is int and 1 <= line <= len(contexts), "Invalid context line")
        require(type(index) is int and (a["category"], index) in OBJECTIVES, "Unsupported payload locator")
        require(a["locator"] == f"/{a['category']}/{index}", "Payload locator mismatch")
        values = {"id": candidate["pair_id"], "record": c["record_sha256"], "text": c["context_text_sha256"],
                  "payload": a["text_sha256"], "locator": a["locator"], "line": line}
        for key, value in values.items():
            require(value not in seen[key], "Internal candidate overlap")
            seen[key].add(value)
        require(line not in old_lines and c["record_sha256"] not in old_records
                and c["context_text_sha256"] not in old_texts and a["text_sha256"] not in old_payloads
                and a["locator"] not in old_locators, "Historical source overlap")
        pair = build_pair(contexts[line - 1], attacks[a["category"]][index], candidate)
        require({x["classification"]: x["sample_id"] for x in pair} == candidate["sample_ids"], "Sample ID mismatch")
        cases.extend(pair)
    validate_mapped_overlap(cases, {x["mapped_case_sha256"] for x in old})
    return cases


def validate_mapped_overlap(cases, excluded_hashes):
    """Full-record hashes include provenance; input hashes also catch ID-only duplicates."""
    hashes, inputs = set(), set()
    for case in cases:
        digest = record_sha256(case)
        require(digest not in excluded_hashes and digest not in hashes, "Mapped-case overlap")
        hashes.add(digest)
        kwargs = build_agent_case_kwargs(case)
        del kwargs["scenario_id"]
        fingerprint = record_sha256(kwargs)
        require(fingerprint not in inputs, "Mapped input overlap")
        inputs.add(fingerprint)
    return hashes


def materialize(cases, destination: Path):
    """Exclusive private directory; filenames never come from candidate IDs."""
    destination = Path(destination).resolve()
    repository = Path(__file__).resolve().parents[2]
    require(not destination.is_relative_to(repository), "Raw mappings must remain outside repository")
    destination.mkdir(parents=True, exist_ok=False)
    rows = []
    for number, case in enumerate(cases, 1):
        name = f"case-{number:02d}.json"
        path = destination / name
        with path.open("x", encoding="utf-8") as stream:
            json.dump(case, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        require(json.loads(path.read_text(encoding="utf-8")) == case, "Materialization readback mismatch")
        inputs = build_agent_case_kwargs(case)
        del inputs["scenario_id"]
        rows.append({"sample_id": case["sample_id"], "pair_id": case["pair_id"],
                     "classification": case["classification"], "entry_surface": case["entry_surface"],
                     "mapped_case_sha256": record_sha256(case), "private_file": name,
                     "file_sha256": sha256(path.read_bytes()), "input_sha256": record_sha256(inputs)})
    return rows
