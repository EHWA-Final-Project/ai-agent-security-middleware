# 최종 QA 보고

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
| 독립 사용자 | PENDING_EXTERNAL_ACCEPTANCE |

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

필수 남은 일: 엄격 ACL/심볼릭링크 가능한 환경에서 해당 회귀, 실제 모델 Library·Playground·ollmcp OFF/A/C 및 핵심 Smoke 완료, 제3자 수용 결과, PM/팀 merge·Freeze 승인. 이번 실행이 실패한 사례를 Recorded로 성공 대체하지 않았다. 실제 CLI 초기화 실패의 lifecycle은 safe_complete=false이며 잠금은 보존했다. 재시도 전 남은 프로세스·부분 기록을 검토해야 하며 safe_complete를 임의로 true로 쓰지 않는다. 별도 harness의 실행 전 거부 기록은 보존 후 그 시도만 정리했다.
