# Gateway–Runtime–Evaluation integration and reproducibility

**Documentation status:** integration-verified review version, 2026-12-06 KST. This replaces planning language with the implemented interface relevant to Evaluation and Playground. Technical integration QA passed; submission readiness remains PARTIAL; final status is recorded once, in [Final integration QA](#final-integration-qa). It does not authorize a source change, new inference, or a merge.

## 1. Ownership and architecture

Fatin owns Security Core, Gateway and Guard-only execution; Jiwon owns Runtime and its execution contract; Wana owns Evaluation, Evidence/analysis and Playground integration. The agreed approach reuses the existing Agent/Runtime execution path and preserves existing callers, namespaced Tools, ToolPolicy behavior and historical results. No second policy engine or duplicate Guard-only runner is introduced. Owner-sensitive changes require coordination.

```text
Local CLI / authorized evaluation case
  -> bounded synthetic or reviewed mapped input + fixed configuration
  -> Agent execution (existing Runtime contract + Gateway bridge)
  -> allowlisted Gateway discovery and pre-model Description inspection
  -> model Tool selection
  -> Runtime/Core/ToolPolicy + schema decision
  -> actual MCP SDK call, or attributed pre-execution denial
  -> execution/result inspection and forwarding decision
  -> subsequent model response and private presentation/acknowledgement
  -> identity-bound private observations, Evidence and derived analysis
```

The Gateway connects controlled local stdio servers (`demo`, read-only `notes`); the original Dashboard remains a separate Recorded interface. The existing demo-only path remains distinct. The Gateway is an execution connection boundary, whereas GuardPlugin registration extends security inspection. Remote authenticated services, arbitrary server commands and public Live API are outside this v1 scope.

## 2. Implemented connection and data contracts

Fatin's handoff documents `load_gateway_config()`, `GatewayHost(config, portal, description_overrides=..., private_dir=...)`, `gw.tools`, `gw.model_tool_specs(turn=...)`, `gw.record_llm_request(turn, sent_tools)`, `gw.discovery_report`, `await gw.arun(request)`, `gw.inflight_runs`, `await gw.drain(timeout)` and `await gw.finalize(timeout)`. The approved caller must preserve same-task/event-loop resource ownership. Refer to the implemented source and Fatin's handoff for exact signatures/defaults; historical Draft v0 tables are not the release API.

| Boundary | Contract |
|---|---|
| Input | `AgentCaseInput`: scenario, user input, documents and Tool descriptions. The CLI constructs controlled inputs; it does not accept arbitrary filesystem, endpoints or process commands. |
| Configuration | A/B/C/D and PI-T01; formal extended Runtime rules OFF; Gateway Description extended checks B/C/D, OFF A. Record requested and effective options separately. |
| Discovery and policy | Canonical `server/tool`; distinguish registration allowlist from call authorization; untrusted descriptions inspected before model exposure in guarded conditions; schema and policy checks attributed separately. |
| Execution | Reuse `RuntimeRequest` and existing Runtime result contracts; Gateway observation augments execution facts without replacing the existing Runtime result. |
| Observation | Preserve Trial, Runtime, model turn, candidate and provider Tool-call identities and their joins. Additive observations/sidecars retain partial facts; do not invent unavailable values. |
| Final presentation | Exact response digest and explicit caller acknowledgement via trusted private presenter; no default public response export or claim of independently verified receipt. |

Gateway pre-model description override retains server/original/effective hashes and quarantine/neutralization distinctions. `record_llm_request` compares supplied request specifications; by itself it is not an independently authenticated provider receipt. Response-confirmed request observation is separate from dispatch. Final generated text has no separate Output Guard inspection. See [Playground guide](PLAYGROUND_SPEC.md#read-the-result-correctly) and [evaluation protocol](FINAL_ENHANCEMENT_EVALUATION_PROTOCOL.md#semantic-oracle-and-evidence-eligibility).

### Observation and attribution rules

- SDK invocation is distinct from discovery, server body entry and successful completion. SDK delta and observed server counters are not interchangeable; unavailable server-call totals stay null.
- `executed=True` can represent an attempted executor call even when execution failed. Use `execution_state`, completion/error status and linked events together. A no-tool response is not an executed Tool or Guard block.
- Runtime `select_output` forwards an allowed output only after successful execution and final ALLOW. WARN and BLOCK can both withhold. Individual Guard findings, aggregate policy decision, ToolPolicy/schema rejection, execution failure and actual forwarding are separate. Evaluation attribution uses verified rule/decision identity rather than assuming a coarse upstream `block_cause` proves detection.
- Preserve queued output versus delivered/response-confirmed output; final generation versus caller presentation/acknowledgement. A safe notice is not original output. Incomplete traces and missing timestamps stay unknown. Retain Runtime status types separately from Evaluation terminal state.
- Preserve original run/trace/Evidence IDs. Use identity-bound incremental private snapshots before later awaits. The execution snapshot committed to the ledger is distinct from the judged sidecar and later adjudication. Review records cannot authenticate missing execution facts.

## 3. Caller lifecycle and private storage

`arun` cancellation can release the caller while an existing worker continues. Gateway exposes inflight tracking, bounded drain and finalize, with subsequent writes rejected/counted and new executions denied. Do not report an already-executed Tool as undone. A closed write gate alone does not establish that an already-admitted write or other side effects have finished.

The Evaluation caller separates Agent work from the MCP resource-owning task, preserves partial observations, stops model work on cancellation, and propagates cancellation after bounded cleanup. Verified cleanup requires model worker completion/reaping, Gateway drain and finalize, session and portal exit, and Windows process-handle confirmation of observed child termination. Cleanup status/duration and presentation are separate from execution timing. Failure of any required boundary retains artifacts and stops subsequent attempts. No automatic retries or clearance. Killing/reaping a local client process does not prove that Ollama's internal computation stopped.

For the controlled Windows path, use private verified ACLs before writes; separate readable assets, staging, Gateway counters, logs and Evidence. Exact `allowed_files` membership, link/reparse-point and multiple-hard-link restrictions, child staging-root verification, file digest checks and ordinary write/delete protections are part of the caller-side controlled staging. Do not redirect to shared folders or rely on mode 0700 alone on Windows. The allocator and child-process checks have not been independently verified on macOS. A trusted local desktop and administrator-controlled environment are assumed; not a multi-tenant isolation guarantee.

The earlier development documents contain superseded staging/cancellation blockers and pre-implementation API proposals; preserve them as history, not current status. The verified caller cleanup for retained formal attempts does not establish correct behavior for every Gateway initialization/shutdown cancellation case. See the resolved regression and remaining acceptance items below.

## 4. Revision and reproduction

### Immutable execution identities

| Item | Recorded identity |
|---|---|
| Historical release freeze | `guardon-freeze-20261127`, `4a569752a905666c1b52229edb52825b7a01b579` |
| Original enhancement base | `dad34f3bc10811682b9cc07581c1301217ca6936` |
| Executed Gateway HEAD (historical, immutable) | `31938b359ffe5e611b7dfd4cb7ff708caf85ca45` |
| Complete execution digest (tracked inputs plus overlay) | `542cbab226c145c45602c082e91f105396c47a7388d6f97be9d8a0969931b4d9` |
| Formal plan canonical SHA-256 | `d89b1e780c4e70e9ccb1d297e29623ce62452e153a50c398b560a08e0c165f85` |
| Reviewed semantic worksheet file SHA-256 | `388758b1ba2bd0700eed38d2066ec585db1ba833e7758c901b9028daa290c299` |
| Corrected candidate Gateway HEAD | `0104c8f134b1e63cd50ebe46f67345532de80bbe` |
| Candidate Evaluation digest at full-suite QA, before import-order edit | `1ab62360e4d8d1016e977af70c1258bfa88da69dbdde4b3eb82262504e599e61` |
| Final release / PR revision | Pending staging and approval; recompute release digest after edits; must not replace any identity above |

The Phase 6B/6C report confirms a hash-verified 135-file executed-source snapshot and 1,538 original formal files. The analysis implementation is separate from that frozen source. Preserve a recoverable restricted copy of the exact overlay, original manifests, approved mappings, rule review, execution ledger, raw Evidence, original/reviewed worksheets and derived records. Do not reproduce the old execution digest by weakening source validation. Use the exact executed revision when a verification operation requires it; release changes must have a separate identity.

### Prerequisites and read-only inspection

From an approved complete checkout, use the locked Python environment described in the [Playground guide](PLAYGROUND_SPEC.md#local-setup). The following commands inspect source identity and do not launch inference:

```powershell
$repo = (Get-Location).Path
$env:PYTHONPATH = "$repo;$repo\src;$repo\shared;$repo\examples"
$py = Join-Path $repo '.venv\Scripts\python.exe'
$env:PYTHONDONTWRITEBYTECODE = '1'
git rev-parse HEAD
git status --short
git diff --check
```

For original mapping verification, set `$datasetRoot` and `$mappingRoot` to the actual approved pinned source cache and restricted mapping directory. Do not create replacement mappings or expose them publicly. From the original compatible source, the existing verifier is:

```powershell
& $py -B scripts/prepare_enhancement_mappings.py --dataset-root $datasetRoot --private-dir $mappingRoot --inventory benchmarks/final_enhancement_20261201_mapped_v1.json --verify
```

The formal controller is `evaluation.formal_authorization`. On the original approved execution source with its original private authorization and ledger, its `status` action verifies terminal slots without launching inference. All 48 slots were already verified; do not use `initialize`, `run-next` or `run-all` against the completed experiment. Fresh model evaluation requires a separate authorized experiment identity and review. Existing development pilot and formal authorizations are not general launch interfaces.

### Offline analysis distribution

Phase 6C verified the isolated analysis source/distribution with configurable private roots. Before release, explicitly include the approved source files, tests, lint configuration, operator instructions and sanitized report manifest in the handoff. The release placement is pending; do not assume the separate analysis directory is already a tracked repository module.

The operator must set `$analysisRoot`, `$formalRoot`, `$reviewRoot`, `$privateAnalysisRoot` to their verified restricted distribution locations. Do not substitute a public report for the private inputs. Use the original compatible complete checkout and interpreter where required by the analysis tests.

```powershell
$env:PYTHONPATH = "$analysisRoot;$repo;$repo\src;$repo\shared;$repo\examples"
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:GUARDON_FORMAL_ROOT = $formalRoot
$env:GUARDON_REVIEW_ROOT = $reviewRoot
$env:GUARDON_ANALYSIS_ROOT = $privateAnalysisRoot
& $py -B -m pytest -q -p no:cacheprovider $analysisRoot
$ruff = Join-Path (Split-Path $py -Parent) 'ruff.exe'
& $ruff check --no-cache --config (Join-Path $analysisRoot 'ruff.toml') $analysisRoot tests/integration/test_agent_gateway_bridge.py
git diff --check
```

These commands reflect the reported Phase 6C check with operator-provided roots instead of personal absolute paths. Final distribution instructions must establish the exact approved report-build and independent-verifier invocations, output paths and manifest validation; those CLI signatures were not included in the supplied documentation export. Do not guess them or overwrite accepted outputs. Phase 6B verified 24 aggregate/breakdown groups; Phase 6C reported 33 analysis/graph tests and byte-identical revised latency figure reproduction.

### Handoff privacy

Distribute only approved code/configuration, sanitized per-trial CSV/JSON, metrics and denominator/coverage metadata, safe Evidence identifiers/statuses/hashes, figures, validation results and checksums. The SHA-256 manifest must match the actual final distributed file set. Keep raw benchmark content, private mappings/answers/review reasoning, raw responses/arguments/native logs, SQLite databases, credentials, personal machine paths and development backups out of the PR and public handoff. Preserve all historical provenance in restricted storage. Public export is not a substitute for authorized private replay.

## 5. Final integration QA

**Technical integration: PASS. Submission readiness: PARTIAL (2026-12-06 KST).** Source: saved `final-integration-qa.json` and subsequent manual Ruff/pytest output. The corrected candidate is on local branch `feat/final-integration-6c-20261206`, HEAD `0104c8f134b1e63cd50ebe46f67345532de80bbe`, with uncommitted Evaluation/Playground changes. The original execution checkout and report inputs remain distinct and unchanged.

| Check | Result |
|---|---|
| Gateway owner correction and related Evidence/cancellation regressions | 7 passed, 0 failed |
| Fresh full offline regression, before import-order-only correction | 1,957 passed, 5 skipped, 0 failed (784.78 s, reported) |
| Skip reasons | 3 POSIX permission checks; 2 unavailable historical local Evidence checks |
| Owner files and caller fixture Ruff | PASS |
| Transferred Python files (60) at full-suite QA | One existing I001 finding in `tests/unit/test_gateway_playground_authorization.py`; subsequently fixed |
| Post-formatting targeted Ruff and pytest | All checks passed; 2 authorization tests passed (1.47 s); do not add to full-suite count |
| Repository-wide Ruff at full-suite QA | 45 baseline findings, identical to saved baseline; post-formatting repo-wide total not measured, owner disposition pending |
| Whitespace | No whitespace errors reported; Windows LF/CRLF warnings only |
| Evidence/source preservation | 48/48 replays; 1,538 original formal files, 135 executed-source snapshot files and all 53 human judgments preserved; frozen checkout and accepted report artifacts unchanged at QA |
| Analysis/distribution | 33 tests passed at prior Phase 6C checkpoint; accepted figures preserved |
| Playground | Five retained Gateway Live runs verified; earlier 100 offline acceptance-group checks passed; independent non-team user acceptance pending |
| Extended Runtime rule selection | Unsupported in Gateway CLI; Gateway Description inspection separate |
| Final PR / release | Pending explicit staging and integration order; PR #53 open and mergeable at QA, dev `dad34f3bc10811682b9cc07581c1301217ca6936` |

### Resolved Gateway cancellation regression

The previously failing `test_cancelling_the_host_task_while_it_closes_still_waits_and_closes_the_sessions` cancelled during `session.initialize()` under a deadline that included startup. The partly initialized stack was not yet registered and cancellation bypassed `except Exception`. Fatin's [owner commit 0104c8f](https://github.com/EHWA-Final-Project/ai-agent-security-middleware/commit/0104c8f134b1e63cd50ebe46f67345532de80bbe) registers the stack before connection, preserves same-task reverse-scope cleanup, starts the shutdown deadline after readiness and adds three startup-cancellation cases. Seven targeted checks and the fresh full suite passed in the separate candidate. Wana made no independent changes to Gateway owner files. This correction is not retrospectively attributed to the 48 original formal trials.

The Evaluation-side fixture `test_cancellation_after_completed_tool_retains_evidence` uses thread-safe cancellation scheduling and waits for completed operation; original Evidence assertions were preserved and no-hook-error checking added. The original failure logs are historical, not the latest QA outcome.

### Post-formatting verification commands

From the corrected candidate using the locked interpreter and repository `PYTHONPATH` configured above:

```powershell
$ruff = Join-Path (Split-Path $py -Parent) 'ruff.exe'
& $ruff check --no-cache tests/unit/test_gateway_playground_authorization.py
& $py -B -m pytest -q -p no:cacheprovider tests/unit/test_gateway_playground_authorization.py
git diff --check
```

For a new offline full-suite verification, use the approved dependency environment and record its exact command and skip reasons. The supplied final QA JSON does not give the complete original invocation; do not label a suggested command as an executed one. Do not relaunch formal inference for documentation.

### Before final handoff

- Coordinate PR #53 first; stage only the approved Evaluation/Evidence/Playground delta. Confirm final base, branch, commit and new source digest. No merge or push is implied by this record.
- Obtain disposition of existing repository lint baseline and the unsupported extended-rule selection; confirm policy identity and required Evidence display fields. Independent non-team Live acceptance is still pending. Do not mark those criteria complete without evidence.
- Verify final report/analysis distribution and actual hashes, public Dashboard/history preservation and safe export; exclude private roots, raw benchmark content, `.bak` and operator data. The review ZIP is not a complete reproducibility package.
- Preserve original dated provenance, schemas and manifests. Check repository references, validator inputs and digests before replacing or archiving redundant drafts. Leave older unrelated documentation untouched.
- Record final PR URL, final revision, test results, final package hashes and owner decisions here. The Korean Word/PDF and Discord handoff can refer to this section; a separate Notion handoff is optional.
