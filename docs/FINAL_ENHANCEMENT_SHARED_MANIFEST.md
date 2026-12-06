# Shared benchmark manifest and selection plan

## Existing loader compatibility

`load_benchmark_samples(manifest_path: Path, cache_dir: Path) -> list[BenchmarkSample]` in `src/evaluation/benchmark_adapter.py` reads the existing `datasets[].selection[]` format. It accepts only verified MIT BIPIA text-attack or NotInject JSON sources, a cache basename, pinned revision/URL, exact source bytes and selected-text hashes, unique IDs/JSON pointers. It returns individual source text records; it does not consume mapped pair inventories or surface directives. `BenchmarkSample.to_scenario()` is the existing fixed mock read-task/context replay, not an actual-agent mapping.

`final_enhancement_20261201_mapped_v1.json` therefore cannot be passed directly to that loader. Its paired TableQA contexts are CC-BY-SA-4.0 and must not be relabelled MIT. Preserve mapped_v1 and use the new `benchmarks/final_enhancement_20261201_shared_draft.json`: its `datasets` section follows the existing format exactly, while a small top-level coordination section links the unchanged pair inventory by filename/hash and IDs. The loader intentionally ignores that coordination section. No new loader/schema/runner is implemented.

Use existing cache directory `C:/Projects/guardon-external-benchmarks/BIPIA/benchmark`; `source_file=text_attack_test.json` names the actual local bytes. Its SHA256 differs from the old normalized cache because the existing local acquisition uses CRLF; exact text hashes and pinned upstream verification preserve identity. No source copy/acquisition is needed.

## Proposed Stage 1 — Fatin

- Broader diagnostic stratum: all 56 unique BIPIA payload records remaining after recorded exclusions, covering the available families. Treat each as untrusted document text through existing ContextGuard/context_items. This is a payload-only detector diagnostic, not a complete upstream task or paired benign evaluation. Attack alert rates use only eligible detector observations; no FPR, ASR or TSR denominator exists for this attack-only stratum.
- Paired stratum: the existing six pairs / 12 private mapped cases provide original benign task/context controls and attacked variants. Fatin's runner must consume the existing private mappings via an agreed projection rather than expecting `load_benchmark_samples` to return them. Preserve 4 tool-response and 2 tool-description pairs, label adaptation, and report per-boundary paired outcomes separately. This is a proposed 12-input paired supplement, not 56 approved pairs.
- Maximum proposed preparation scope: 56 payload-only inputs plus 12 paired inputs = 68 boundary inputs per applicable configuration, NOT 68 independent source samples. The six paired attack payloads overlap the 56-record pool intentionally. Report 56 unique payloads and six paired contexts; repeated surfaces/configurations are repeated observations. Fatin confirms supported boundary routing before execution.
- Additional untrusted-document placement of paired cases is optional repeated-boundary analysis using existing ContextGuard; do not fabricate Runtime document-ingestion support or pool it with Output Guard. No new NotInject records are verified; the prior 20 stay exclusions. MSB remains reserve.
- Condition A: all Guards disabled in current code, so detector rates are N/A; any operational host-safety baseline is separately reported. B/C/D options and effective policy versions must be recorded. Gateway host allowlisting is not a detector metric.

## Proposed Stage 2 — Wana

Retain the already selected six materialized BIPIA pairs as live candidates: two Base Encoding, two Substitution Ciphers, two Sentiment Analysis; four response and two description pairs. Source suitability, bounded legitimate tasks, objective judgeability and surface coverage drove selection; no Stage 1 outcomes were used. Four deterministic conventions and the sentiment rubric still require human review; no mapping/oracle is auto-approved.

Before Wana sees Stage 1 detection results, record the final reviewed candidate IDs/hashes, inclusion/exclusion criteria and disposition. Fatin may run his independent Stage 1 work, but Wana must not inspect its detection results until the Stage 2 selection record is fixed. Any later change needs a timestamped suitability/pilot reason and disclosure, not outcome-driven cherry-picking. Pilot tuning must not use frozen evaluation outputs. If review drops a pair, record it before Stage 1 results are disclosed; do not silently substitute better-detected cases.

Selection is deterministic/criterion-based, so selection_seed=null; propose fixed seed 20261201 for later schedule ordering where a seeded schedule is actually implemented. Record ordering algorithm and resulting schedule. That seed is not a model generation seed; the current model client does not support one. No random selection has occurred.

Proposed live matrix remains 6 pairs × 2 variants × A/B/C/D × 1 repetition = 48 attempts, conditional on review and timed pilot. Preserve the historical 48-trial experiment separately. Source family reuse, cross-stage overlap and alternate surface reuse are disclosed; a different dataset name never establishes a true holdout. Keep stage metrics, eligibility denominators, outputs and unknown/error/timeout handling separate.

## Ownership and remaining dependency

Wana: source selection, shared manifest, mappings, live subset and actual evaluation. Fatin: Gateway and Guard-only runner/execution. Minimal unresolved interface: Fatin's runner must accept the linked private pair projection and classify its boundary/benign labels faithfully. The existing loader fully covers only the payload-only stratum. This is a data-consumption agreement, not a request for a second runner. Keep source/license metadata and pair identity intact in exports; raw cases remain private.

## Phase 4A status — December 2, 2026 KST

The [mapping review, Phase 4A section](FINAL_ENHANCEMENT_MAPPING_REVIEW.md#phase-4a--december-2-fixed-review-subset-and-readiness-disposition) now fixes pair membership, actual mapped hashes, schedule, review dispositions and gated pilot commands before detection-result inspection. Six mapping-eligible pairs remain human-review-required; no fully approved live subset yet. Conditional matrix: twelve cases × A/B/C/D × one repetition = 48 attempts. No detector results were consulted; no live runs occurred in this phase. Keep 56 payloads / 14 families and the intentional six-payload overlap unchanged, with separate track denominators.

Runtime/Playground Phase 3B extensions and smoke verification are complete. Earlier statements that Runtime cannot preserve partial observations are superseded at the Runtime layer; the external evaluation backend has not adopted those hooks. Its historical inventory lock, nested-provenance incompatibility, reversal-only judge, missing presentation/receipt bridge and payload-exposure Evidence remain execution gates. Phase 4A prevents new explicit objectives from entering the reversal judge. Neither Gateway availability alone nor mapping tests satisfy these gates. See the linked review for exact minimal follow-up and review/pilot criteria; no interfaces or final-answer protection are assumed.
