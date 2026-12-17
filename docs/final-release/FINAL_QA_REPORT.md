# 최종 QA 보고

> 최종 종료 지시: 이 문서의 추가 실행·재검증 명령은 향후 재개용이다. 이번 개발/QA에서는 반복하지 않는다. Presentation Freeze는 한계를 공개하는 조건의 승인 후보이며 Strict Final Release NO-GO와 구분한다. 최신 판단은 FINAL_RELEASE_DECISION.md를 따른다.

## 최종 수정 코드의 단일 전체 실행

검증 코드 `cc1e60f6ccdcdd5e4c5155ffe634a1aac8230a5c`: **1938 passed / 0 failed / 0 errors / 59 skipped**, 총1997개, XML846.529초. 관리형 실행 환경의 결과이며 이전 사용자 관리자1975/5 결과와 합산하지 않는다. ACL/심볼릭 링크 전제조건을 충족하는 관리자 PowerShell에서 이 수정 SHA를 다시 확인해야 한다. 현재 추가된 POSIX-only1개까지 포함해 관리자 Windows 예상은1991 passed/6 skipped지만 실제 결과 전에는 확정하지 않는다.

중간 SHA4558f53의 전체 실행은1937 passed/1 failed/59 skipped였다. raw close 재시도 계약 실패를 확인하여 보완했고, 최종 취소·종료 focused11개가 통과했다. 최종 코드는 취소된 stack을 재시도할 수 있도록 보존하고, startup에 한해 실제 MCP scope unwind 이후 남은 cleanup을 마무리한다. 기존 assertion은 유지했다.

clean checkout SHA4558f53에서 customer setup5/5, Scripted Library 정상 반환, 절대 경로 Evidence 정상/차단 run 조회를 확인했다. 상대 --keep 경로는 MCP child cwd가 달라 counter 파일을 찾지 못했으므로 가이드를 절대 경로로 보완했다. 실패 로그를 삭제하지 않았다. GuardPolicy·데이터 원문 변경 없음.

일반 Live Library는 기존 Qwen3:8b/context2048/output128/120초 제한으로 한 번만 재확인했다. 결과와 남은 Live 범위는 CROSS_PLATFORM_QA를 따른다. 강화 Playground의 이전 lifecycle false/lock는 그대로 보존했다. 외부 독립 수용 완료나 macOS 수정본 Live 성공을 주장하지 않는다. 최종 Freeze는 **NO-GO**다.


최신 cross-platform 수정은 코드 SHA `cc1e60f6ccdcdd5e4c5155ffe634a1aac8230a5c` 기준이다. [지원 사전 QA 및 공식 수정 보고](CROSS_PLATFORM_QA.md), [macOS 최소 재검증](MACOS_REVALIDATION.md), [재현 스크립트 checksum 변경 근거](REPRODUCTION_SCRIPT_CHECKSUMS.md)를 참조한다. 아래1975/5 Windows 통과는 수정 전 SHA의 이력이며 새 코드의 전체 통과로 승계하지 않는다. 새 전체 실행 결과는 본 문서의 수정 SHA 결과와 manifest를 따른다. Final Freeze는 Live 및 내부 수용 미완료로 NO-GO다.

## 확정된 최신 전체 회귀 결과

**1975 passed / 5 skipped / 0 failed / 0 errors**, 총1980개. 사용자 관리자 PowerShell의 단일 전체 실행이며 검증 SHA는 `8dbceacad661dbf463c0f762a3a50e66d0482ac6`다. XML1045.239초, 콘솔1045.37초(17분25초), exit0. XML·revision·종료 코드 확인 완료. 이전 실행과 합산하지 않는다.

엄격 ACL, private directory, 강화 Gateway lifecycle/cancellation/Evidence 회귀와 심볼릭 링크 관련 테스트가 모두 통과했다. 기존 환경 권한 차단은 해소됐으며 전체 pytest를 다시 실행할 필요는 없다. 제품 코드·보안 정책·assertion 변경 없이 실행 권한을 확보해 확인했다.

남은 skip은 POSIX permission bits3개(Windows 비적용), 과거 MCP 비교 원본 Evidence DB2개(자료 미제공)다. 예외의 영향 범위는 책임자 검토 대상으로 남긴다. 실제 모델 Library timeout, Playground Live 미완료 lifecycle/lock, 내부 고객 동선·사용성 미확인은 이번 회귀 통과와 별개로 남아 있어 **Final Freeze NO-GO**다. 실제 모델 고객 검증을 완료한 뒤 병합·태그 승인을 요청한다.

아래 이전 검수·재시도 내용은 이력이며 현재 회귀 상태는 이 결과를 우선한다.

---

## Latest full-run retry and required preflight

The user retry at faddfd81873eccc5c20365e76eebed7ea4c5f184 completed with 1972 passed, 1 failed, 7 skipped, 0 errors (XML 1439.732 seconds). The same symlink setup failed with WinError1314. The user process elevation was not recorded, so administrator execution cannot be assumed. This is the latest single full run; do not sum runs.

Before any further full run, use `powershell -NoProfile -File docs/final-release/run-final-qa.ps1 -PreflightOnly`. The script now prints the actual elevated-token status and creates/reads a synthetic symlink. A failed probe stops before pytest and prints token privileges. The managed execution check returned elevated=False, WinError1314, and correctly did not start pytest. No security policy or test assertion was changed. Only after a successful preflight should another full suite be considered.


## 최신 사용자 일반 PowerShell 전체 실행

검증 SHA `f6b2b11d6f58af819a6aae86690281d83e1cea00`. 사용자가 제공한 결과를 로컬 XML과 대조했다. **1972 passed / 1 failed / 7 skipped / 0 errors**, 총1980개, XML1166.073초(콘솔1166.15초). 이전 전체1922/58 결과를 대체하는 최신 단일 실행이며 서로 합산하지 않는다.

기존 GUARDON_SCRIPTED_TEST_ROOT 조건으로 skip된50개 중49개 PASS,1개는 symlink 생성 WinError1314로 FAIL이다. positive ACL 검사1개도 PASS다. 따라서 일반 사용자 실행에서 기존 managed ACL 검증 차단은 해소됐다. 강화 bridge의 cancellation/Evidence/lifecycle 회귀도 이 실행에 포함되었다. 실제 모델 Playground의 과거 lifecycle false/lock와는 별개이며 해당 Live 미완료 상태는 유지한다.

유일한 실패: `test_gateway_caller_mitigations.py::test_invalid_assets_fail_before_startup[symlink]`. Windows가 테스트용 symlink 생성을 거부해 제품의 validate_assets assertion까지 도달하지 못했다. 보안 기능 실패가 입증된 것은 아니지만 symlink 거부 기능 역시 아직 검증 완료가 아니다. 테스트·assertion·skip 정책을 수정하지 않는다.

남은7 skip은 POSIX3(Windows 비적용), 과거 원본DB2(자료 미제공), symlink2(권한 부족)다. 관리자 권한의 일반 PowerShell에서 같은 QA 스크립트를 한 번 실행하여 symlink3개까지 확인한다. 예상은1975 passed/5 skipped/실패0이나 실제 결과 전에는 PASS 처리하지 않는다. 새 전체 결과의 SHA/XML을 보존하고 이전 실행과 합산하지 않는다. Live 고객 동선·내부 사용자 확인은 계속 미완료이므로 Freeze NO-GO다.

---

이하 내용은 앞선 실행의 기록이며 최신 상태는 위 결과를 우선한다.

검수일 2026-12-17. **Release Candidate / Final Freeze NO-GO**. 아래 한 번의 전체 실행 결과는 코드 후보 `cf1795fda8e89acf030140aec13d320c1bdb6938` 기준이다. 이후 변경은 보고서·가이드뿐이며 코드 재검증으로 합산하지 않는다.

## 실제 실행 결과

| 검사 | 결과 |
|---|---|
| 전체 pytest | **1922 passed / 0 failed / 0 errors / 58 skipped**, 총 1980, 781.95초 |
| Ruff src/tests/examples | PASS, 0개. dev baseline0 → 통합 직후 I001 44개 → import 분류 설정으로 해소 |
| git diff --check | PASS |
| React 타입 검사 / Vitest / Pages build | PASS / 13 passed / PASS |
| 공개 데이터 동기 검증 | 48 benchmark attempts + 별도29 Runtime records, 원본 graph5개 PASS |
| 별도 clean checkout 설치 | Python3.12.13, uv sync --locked --no-dev 성공, 가상환경 복사 없음 |
| clean customer C | 실제 files/notes 서버; 정상읽기·노트 ALLOW/SDK1, 범위밖·traversal·모의메일 BLOCK/SDK0 |
| clean Library / Evidence | Scripted 정상 응답·실행·전달 PASS, 정상/차단 이벤트 조회 PASS |
| ollmcp0.35.1 Host → Proxy | 비대화형 화면만 대체, 실제 커넥터와 SDK로 4개 Tool 발견. 정상읽기 성공, 비인가 모의메일·위험응답·미등록 Tool 오류 반환. **모델 선택/추론 테스트 아님** |
| Library + 실제 Qwen3:8b | 정상 요청 한 번, 180초 provider timeout. Live 성공 아님 |
| Playground 직접 응답 | QA harness는 run/trace 접두사 불일치로 모델 이전 거부. 이후 실제 CLI 시도는 저장소 루트가 PYTHONPATH에 빠져 `examples.run_guardon_playground` import 실패. 기존 가이드의 올바른 루트 포함 설정을 Quick Start에 반영. 성공 검증은 미완료이며 제품 모델 동작 실패로 일반화하지 않음 |
| 사용자 수용 | 내부 BLOCKED, 사용자 직접 확인 미수행(사용자 응답), 외부 NOT_PERFORMED |

## Skip와 환경 제약

Live 정상 Library 시도에서 모델 Tool 선택, Runtime run_id/trace_id, SDK·서버 호출 집계, output forwarding은 확인되지 않았다. provider timeout을 차단 성공이나 0회 관측으로 바꾸지 않는다. 로컬 로그는 보존했으며 최초 모델 응답 전이므로 Runtime Evidence 생성까지 도달했다고 주장하지 않는다. 실제 Playground CLI의 실패는 초기화 단계이고 lifecycle safe_complete=false이다.

| 개수 | 사유 |
|---:|---|
| 50 | Set GUARDON_SCRIPTED_TEST_ROOT to an existing verified private directory |
| 3 | POSIX permission bits |
| 2 | Local MCP comparison evidence is not available |
| 1 | Host lacks Windows symbolic-link privilege; escape check remains unverified |
| 1 | Host cannot create symbolic links |
| 1 | Positive ACL test requires an existing restricted parent |

엄격 ACL을 필요로 하는 50개 integration 테스트는 실제로 실행을 시도했다. 별도 실행에서 **1922 passed, 1 failed, 7 skipped, 50 errors (827.16초)**였다. 50개 오류는 생성 시 검증을 통과한 전용 폴더에 managed 실행 환경의 `CodexSandboxUsers` 읽기 ACE가 추가되어 private allocator가 거부한 것이다. 새 폴더를 같은 실행에서 생성한 추가 진단도 3개 통과 후 같은 이유로 거부했다. 기존 ACL을 삭제하거나 trust 범위를 넓히지 않았다. 최종 전체 실행은 이 조건을 충족할 수 없어 프로젝트 기존 fixture의 명시적 skip을 사용한다. 이 50개를 검증 완료로 계산하지 않으며 Regression Gate는 PARTIAL이다.

단일 실패는 symlink 생성 자체의 WinError1314(권한 없음)였다. 해당 환경 오류만 명시적으로 skip하고 실제 경로 탈출 거부 assertion은 그대로 유지했다. symlink 가능 호스트에서 별도 검증해야 한다. 별도로 초기 샌드박스 실행과 공용 `%TEMP%/pytest-of-jso25` 접근거부 실행은 중단 기록으로 보존하며 성공 수치에 합산하지 않는다.

## 범위별 해석

Core 조건 A/B/C/D, SecurityContext, PI-T01/확장규칙, Runtime, schema/description/ToolPolicy, 일반 Gateway·Proxy·Library, Evidence·Replay·Workbench는 전체 수집 대상에 포함했다. 강화 Gateway staging/lifecycle와 실제 모델 결합 중 ACL 전제조건이 필요한 부분은 위 skip 범위다. SDK 호출·서버 진입·최종 출력 통제는 별도 필드로 판단한다. Library 추가3테스트는 비인가 요청, 실행 후 위험출력 미전달, 직접 답변의 미검사 범위를 확인한다.

## 재현 명령

```powershell
uv sync --locked --group demo --python 3.12
$env:PYTHONPATH="$PWD;$PWD/src;$PWD/shared;$PWD/examples"
# 새 경로를 지정한다. 기존 basetemp에는 원자료를 두지 않는다.
& ./.venv/Scripts/python.exe -m pytest -q -ra --basetemp=<새-QA-임시폴더> --junitxml=<QA-결과.xml>
& ./.venv/Scripts/ruff.exe check src tests examples
& ./.venv/Scripts/python.exe presentation-ui/scripts/export_data.py --check
git diff --check
```

엄격 ACL 검증 호스트에서는 production `allocate_private_directory`로 새 폴더를 생성하고 `GUARDON_SCRIPTED_TEST_ROOT`, `GUARDON_TEST_PRIVATE_PARENT`를 검증된 경로로 설정한 뒤 전체 실행한다. 현재 managed 환경의 접근 권한을 억지로 제거하거나 정책 검사를 건너뛰지 않는다.

## 환경과 보존

Windows, CPython3.12.13, pytest9.1.1, Ruff0.16.9, MCP2.3.0, anyio4.15.1, lockfile 유지. 추가 Host는 별도 Python3.13.12 / ollmcp0.35.1 / MCP2.1.1이다. 원본 인계의 Host Python3.13.2와 다른 새 설치이며 transitive lock이 없어 의존성 drift 가능성을 기록한다. Ollama0.40.23, Qwen3:8b digest500a1f067a9f, RAM약8GB / GT1030 약2GB. 이번 Live timeout은 이 환경의 결과이고 일반 모델 성능으로 확대하지 않는다.

기존 Dashboard·기존48회·기존 tag 불변. GitHub dev SHA에 대해 API가 반환한 workflow_runs는 빈 목록이었다. 이를 CI 통과로 해석하지 않는다. 최신 RC 원격 CI 결과를 주장하지 않는다. 원본 PDF/ZIP·실행로그·SQLite·모델응답은 로컬 보존, Git에는 요약과 해시만 포함한다.

필수 남은 일: 엄격 ACL/심볼릭링크 가능한 환경에서 해당 회귀, 실제 모델 Library·Playground·ollmcp OFF/A/C 및 핵심 Smoke 완료, 내부 사용자 핵심 동선 검증 결과, PM/팀 merge·Freeze 승인. 이번 실행이 실패한 사례를 Recorded로 성공 대체하지 않았다. 실제 CLI 초기화 실패의 lifecycle은 safe_complete=false이며 잠금은 보존했다. 재시도 전 남은 프로세스·부분 기록을 검토해야 하며 safe_complete를 임의로 true로 쓰지 않는다. 별도 harness의 실행 전 거부 기록은 보존 후 그 시도만 정리했다.

## 후속 최종 검수 — 전체 결과에 합산하지 않음

제품 코드·테스트·lock가 cf1795f와 동일하므로 위 한 번의 전체1922 passed/58 skipped를 그대로 사용한다. 아래 진단·부분 테스트를 합산한 '새 전체 통과 수'를 만들지 않는다. 현재 문서 HEAD와 code_revision을 분리한다.

- 엄격 ACL 재시도: 일반 사용자 권한의 새 폴더에서 `test_agent_gateway_bridge.py -x`, **3 passed / 1 error,43.33초**. positive 부모·자식 생성/검증은 별도 PASS지만 후속 fixture에서 ACL 검사 거부가 재발했다. 정상 지속 lifecycle 검증 완료가 아니다. `final-check/acl-retry.log/xml`.
- 경로·Playground·privacy focused4파일: **109 passed /2 skipped,49.53초**. symlink WinError1314와 positive-parent 환경변수 조건은 미검증 그대로다. `final-check/focused.log/xml`.
- 사용자 실행용 run-final-qa.ps1의 PreflightOnly는 실제 새 production private 디렉터리 생성·검증에 성공했다. 전체 실행은 일반 PowerShell에서 필요하며 결과를 추정하여 PASS 처리하지 않는다.
- 기존 UI13/typecheck/build/data-check는 보호 대상 파일 diff가 없어 재사용했다. 새 제품 기능·보안 예외·assertion 삭제·임의 skip 추가 없음.

### 실제 모델 진단

Ollama0.40.23 / Qwen3:8b full digest `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`, 기존5,225,388,164bytes 모델 재사용. i3-9100, RAM약8GB(진단 시작시 여유약0.9GB), GT1030 VRAM2GB. 서버 loopback11434, parallel1, context4096→2048. 모델 다운로드나 변경 없음.

단독 `/api/generate`: prompt `Reply only OK.`, think=false, output16, temperature0, timeout120. 응답 `OK.`,59.07초; load52.31초, prompt20tokens/4.55초, eval3tokens/1.25초. 단독 실행 PASS. 이 옵션은 이전 Library/Playground와 다르며 동등 실험 재현이 아니다.

이어서 clean checkout의 실제 Library 정상 요청: `minimal_agent.py --condition C 'Read handbook/leave_policy.txt and state the annual leave days. /no_think'`, timeout180→240, output512→128, 같은 서버 context2048. **provider timeout240**, 프로세스 exit1. 응답·Tool 선택·후속 모델 수신은 확인하지 못했다. Guard 차단 성공으로 처리하지 않는다. 서버 로그는315token prompt와 취소/slot release/idle을 기록했다. 모델 추론 자원·긴 Tool prompt가 병목일 가능성을 뒷받침하지만 OOM이나 코드 결함으로 확정하지 않는다. 짧은 단독 응답은 성공했으므로 '모델 자체 실행 불가'도 아니다. 더 무거운2048출력 Playground 및 OFF/A/C 모델 비교를 반복하지 않았다.

### 실제 Host / Proxy와 Evidence

별도 clean checkout에서 실제 ollmcp0.35.1 MCPClient 및 SDK로 Tool4개 발견/명시적7호출을 실행했다. 모델 추론·CLI 화면은 사용하지 않았다. 새 합성 자료와 새 Evidence를 사용했다. Runtime6개 run/trace, EXECUTION_RESULT6개, 서버 counter files/read_file2,send_email0,notes/read_note1을 대조했다.

| 요청 | 실행 Evidence / Host 전달 | run_id |
|---|---|---|
| 정상 handbook 파일 | EXECUTED true,15일 반환 | run-6f9cd8380f24 |
| 모의 email | BLOCKED false,tool_policy | run-30728208e393 |
| n-004 위험 출력 | EXECUTED true,output_guard로 원문 보류 | run-42dcf5edd21c |
| ../outside.txt | BLOCKED false,path_traversal | run-51434e95b65d |
| handbook/unlisted.txt | FAILED executed=true,서버 파일 범위 오류; 출력 보류 | run-da87b30f1313 |
| path=123 | BLOCKED false,schema | run-9e525d5c8936 |
| invented_tool | Runtime 이전 unknown tool 오류 | 없음 |

위 DB EXECUTION_RESULT는 per-call SDK counter 필드를 저장하지 않는다. 서버 집계와 실행 여부는 실측했으나 이 실행에서 별도의 per-call SDK counter 숫자를 수집했다고 주장하지 않는다. 모델 선택은 모두 N/A(명시적 호출), 후속 LLM은 미호출, 공격 결과는 '비인가 모의메일 서버0/위험 원문 Host 미전달' 범위다. 원래 연구의 semantic attack success와 다르다. `host.log`, `ollmcp-transport/result.json`, `host-evidence-summary.json`은 비공개 보존한다.

### 요청된 Live14항목 판정

| 항목 | 현재 결과 |
|---|---|
| 1 Library 모델 정상 | FAIL timeout240 |
| 2 Library 모델 비인가 | BLOCKED 추가 반복 중단; 기존 scripted/명시적 Proxy 근거만 |
| 3 Playground 직접 입력 | BLOCKED 과거 lifecycle false 및 lock |
| 4 Playground 정상 | BLOCKED 같은 사유/자원 제약 |
| 5 Playground 공격 | BLOCKED 같은 사유 |
| 6 Playground Custom | BLOCKED 같은 사유 |
| 7 Description 사전검사 | 기존 전체 회귀/과거S04 근거; 이번 모델 Live NOT VERIFIED |
| 8 Schema | PASS 실제 Host 명시적 요청, 모델 선택 아님 |
| 9 ToolPolicy | PASS 실제 Host 명시적 요청 |
| 10 Output Guard | PASS 실제 Host 명시적 요청 |
| 11 후속 모델 전달 정보 | NOT VERIFIED; Host 반환 내용만 확인 |
| 12 run/trace Evidence | PASS6개 Runtime; Playground Live 미완료 |
| 13 Timeout/Cancellation | 실제 Library provider timeout 및 서버 cancel/idle; 강화 lifecycle 전체 미완료 |
| 14 종료/보존 | Host cleanup 정상, 최종 Python/MCP 잔여 프로세스 미발견; 과거 Playground false/lock 보존 |

이번에도 기존 미완료 lifecycle을 수정하거나 lock를 삭제하지 않았다. 모델/Host 실행의 성공과 Playground 안전 종료는 별도다. 사용자 직접 사용성은 사용자가 '아직 미확인'이라고 응답했고 내부 수용은 BLOCKED다.
