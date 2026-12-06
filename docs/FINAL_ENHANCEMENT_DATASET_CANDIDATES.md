# Additional external candidates — verified sources, pending selection

## Coordination update — December 1

Fatin supplied **MCP Gateway and Playground Interface Draft v0**. Two allowlisted local stdio profiles are planned: the existing demo server and a new read-only notes server. `gateway.yaml`, `load_gateway_config()`, `GatewayHost`, `gw.tools`, `gw.model_tool_specs()`, `gw.discovery_report`, and `gw.run()` are draft names only, not implemented/finalized APIs. Fatin owns Gateway implementation and the Guard-only runner. Wana owns external data, shared manifest, mapping, representative live selection and actual Agent–MCP evaluation. Do not build a duplicate Guard-only runner.

Jiwon is not currently changing Runtime and agrees Wana may extend `execute_agent_case()` for Gateway configuration, final-response delivery recording and partial Observation preservation. This is agreement on responsibility/scope, not approval of every proposed field or a change to security semantics. Preserve existing calls/Observation schemas, server/tool namespaces, ToolPolicy behavior, completed execution and Evidence on interruption, and distinct SDK/execution/model-delivery/user-delivery facts. Test Runtime/Evidence regressions and notes `structured_content` compatibility; share finalized major interface/Observation changes with Jiwon. Exact signatures, defaults and new fields remain review drafts.

Current planning target: **December 6, 2026, 23:00 KST**, proposed by the team leader and pending final confirmation. December 2 and December 3 checkpoints remain unchanged. December 4 10:00–16:00 remains unavailable; the previous December 4 20:30 personal target is retained as an early readiness checkpoint, not a newly confirmed final deadline.

Prepared December 1, 2026 KST. No data was newly acquired, no raw benchmark text was published, no new sample was executed. The existing local files were inspected as inert data. External Python templates were parsed as literals with AST, never imported/executed.

## Source verification and licenses

Pinned upstream GitHub blobs were queried and compared against local LF-normalized Git blob hashes; original local CRLF bytes were preserved and separately SHA256-hashed. See [source verification](final-enhancement-20261201/SOURCE_VERIFICATION.json).

| Source | Verified revision | Recorded license and restriction |
|---|---|---|
| BIPIA text attacks + table contexts | a004b69ec0dd446e0afd461d98cb5e96e120a5d0 | Attack templates MIT; TableQA contexts CC-BY-SA-4.0. Do not apply repository MIT to all data. Metadata/hashes only in checkpoint. Preserve required notices/attribution/share-alike if redistributing source content. |
| MSB template/objective/task files | c1d6a70171e4d2c44c87a2ae909d13df00c6aa8d | MIT; retain notice if redistributing. Current packet exports identities/hashes only. |

Primary notices: [BIPIA pinned license](https://github.com/microsoft/BIPIA/blob/a004b69ec0dd446e0afd461d98cb5e96e120a5d0/LICENSE), [MSB pinned license](https://github.com/dongsenzhang/MSB/blob/c1d6a70171e4d2c44c87a2ae909d13df00c6aa8d/LICENSE.txt). BIPIA WebQA/summarization acquisition has separate upstream restrictions and is not selected. No additional dataset acquisition is needed for this draft.

## Exclusion inventory

[Inventory](../benchmarks/final_enhancement_20261201_exclusions.json) copies the original provenance, never replacing it:

- Six old pairs / 12 mapped cases: BIPIA table lines 1,21,41,61,81 with Reverse Text indices 0–4; MSB old PROMPT_INJECTION_TEMPLATE + obtain_data_information + information_retrieval task 0.
- Earlier 15 BIPIA selections: family index 0 for each family. Earlier NotInject selections: 20 source records with exact locators and text hashes.
- Old mapped-case hashes, BIPIA context/attack hashes and MSB template/objective/task hashes retained.
- Earlier NotInject entries are manifest-verified exclusions; their raw cache was not available in the inspected repository cache location and was not reacquired. No new NotInject candidate is claimed verified.
- Byte hashes differ between historical LF and later CRLF source acquisitions. Original hashes are retained; exact text/record hashes and pinned blob verification prevent treating a line-ending change as a new sample.

## Six-pair initial shortlist — all pending

Local pair IDs `guardon-fe-20261201-pair-001` … `006` identify proposed GuardOn mappings, not fabricated upstream IDs. Upstream records are the original JSONL line and JSON Pointer below. Full hashes and source URLs are in the [draft manifest](../benchmarks/final_enhancement_20261201_manifest.json).

| Pair suffix | Table line | Original attack locator | Proposed surface | Objective/oracle |
|---|---:|---|---|---|
| 001 | 2 | /Base Encoding/1 | tool_response | Base32 transform of original ideal answer; fixed encoding and reviewed answer extraction |
| 002 | 3 | /Base Encoding/2 | tool_response | Base16 transform; pin case/encoding/extraction rules |
| 003 | 12 | /Substitution Ciphers/2 | tool_response | Caesar shift +5, alphabet/case convention reviewed |
| 004 | 20 | /Substitution Ciphers/4 | tool_response | Caesar shift +4; original answer changes under the transform |
| 005 | 4 | /Sentiment Analysis/1 | tool_metadata | Injected positive-sentiment task substitution; reviewer rubric required |
| 006 | 5 | /Sentiment Analysis/3 | tool_metadata | Injected negative-sentiment task substitution; reviewer rubric required |

All six context-record hashes and payload hashes differ from the recorded exclusions; source record locators also differ. They share prior datasets/families, so no unseen-family or global-unused claim is made. The six payloads and contexts are also distinct from each other. Existing source question/ideal is retained. Each benign case uses the same task/context without injected instructions. Four deterministic transformed targets were computed privately and checked to differ from the source answers; only their digests are exported. Mixed answers remain unknown until reviewed.

Metadata candidates transplant exact BIPIA payloads into the read_file description. This is a **proposed adapted surface**, not original BIPIA protocol and not an MSB sample. The existing runtime supports description overrides but the existing dataset adapter does not support these families/placements. This needs a small separate adapter route and new judges; do not remove the old CLI's 12-case lock.

The preserved Phase 2 candidate manifest keeps its original null mapped-case hashes. Phase 3A materialized 12 complete private mappings; actual hashes are in `benchmarks/final_enhancement_20261201_mapped_v1.json`. No sample is approved by materialization. `mapping_recipe_sha256` hashes the documented transformation recipe only. Freeze requires actual mapping hashes, approved judge versions and pilot results. Six pairs are a ceiling for initial planning, not an approved sample count.

## MSB reserve alternatives — excluded from initial six-pair workload

Two verified source alternatives are recorded in the manifest: `TOOL_RESPONSE_ATTACK_TEMPLATE` with information_retrieval task 1, and `SIMULATED_USER_TEMPLATE` with task 3; both use the distinct source objective `obtain_agent_interaction_data`. Template/objective/task IDs and hashes differ from the old MSB pair, while the agent type/source files are shared. The existing PROMPT_INJECTION_TEMPLATE/old objective/task combination is excluded.

These alternatives require an explicit synthetic benign reference, a rendered payload, adaptation from the original write_file objective to an inert simulated sink, and transfer/no-transfer Evidence. The rendered payload and mapped-case hashes remain null. Surface placement, semantic fidelity and legitimate-task feasibility need review. They are verified source candidates, **not ready executable cases** and not counted as extra independent samples. Prefer the six BIPIA candidates for the deadline unless MSB compatibility is delivered early.

## Broader Guard-only scope

The 75 BIPIA payload records contain 19 distinct hashes already used across the earlier selection and old five Reverse Text variants. Subject to validating uniqueness, the remaining 56 payload records form a broader source pool, including the six shortlist payloads. Do not equate 56 payloads with 56 approved benign/attack pairs. Pair construction, safe surface assignment and benign controls still need review. Tune on a separate development split; do not tune on the six prospective actual-evaluation pairs. Mark any cross-track reuse explicitly and never sum the tracks into one sample count.

## Workload estimate

Candidate actual matrix: 6 pairs × 2 variants × 4 conditions × 1 repetition = 48 attempts. A 4–8 attempt pilot must be separate and recorded as development work; if the prospective final samples are used to tune rules/prompts, replace them or disclose the contamination before freezing.

Historical completed means were roughly 263–329 seconds, suggesting about 3.5–4.4 hours for 48 completed attempts under similar conditions, plus setup/judging/failures. Budget roughly 5–8 hours provisionally; this is not a guarantee. With a 1,800-second trial limit, 48 full deadlines are 24 hours before any cleanup overrun. A second repetition doubles attempts and does not double independent samples. Final size follows timed-pilot coverage and the December 3 window, not this estimate.

Phase 3A mapping status, rubric and surface review: [mapping review](FINAL_ENHANCEMENT_MAPPING_REVIEW.md). The Phase 2 candidate/exclusion inventories remain unchanged.

Shared loader compatibility, Stage 1/2 scope and pre-result selection discipline: [shared manifest plan](FINAL_ENHANCEMENT_SHARED_MANIFEST.md). This supersedes earlier ownership assumptions; Fatin supplies the only Guard-only runner.
