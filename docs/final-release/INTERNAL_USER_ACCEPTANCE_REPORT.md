# Internal Clean-environment Reproduction & User Acceptance

> 최종 종료 지시: 이 문서의 추가 실행·재검증 명령은 향후 재개용이다. 이번 개발/QA에서는 반복하지 않는다. Presentation Freeze는 한계를 공개하는 조건의 승인 후보이며 Strict Final Release NO-GO와 구분한다. 최신 판단은 FINAL_RELEASE_DECISION.md를 따른다.

최신 cross-platform 수정은 코드 SHA `cc1e60f6ccdcdd5e4c5155ffe634a1aac8230a5c` 기준이다. [지원 사전 QA 및 공식 수정 보고](CROSS_PLATFORM_QA.md), [macOS 최소 재검증](MACOS_REVALIDATION.md), [재현 스크립트 checksum 변경 근거](REPRODUCTION_SCRIPT_CHECKSUMS.md)를 참조한다. 아래1975/5 Windows 통과는 수정 전 SHA의 이력이며 새 코드의 전체 통과로 승계하지 않는다. 새 전체 실행 결과는 본 문서의 수정 SHA 결과와 manifest를 따른다. Final Freeze는 Live 및 내부 수용 미완료로 NO-GO다.

## 확정된 최신 전체 회귀 결과

**1975 passed / 5 skipped / 0 failed / 0 errors**, 총1980개. 사용자 관리자 PowerShell의 단일 전체 실행이며 검증 SHA는 `8dbceacad661dbf463c0f762a3a50e66d0482ac6`다. XML1045.239초, 콘솔1045.37초(17분25초), exit0. XML·revision·종료 코드 확인 완료. 이전 실행과 합산하지 않는다.

엄격 ACL, private directory, 강화 Gateway lifecycle/cancellation/Evidence 회귀와 심볼릭 링크 관련 테스트가 모두 통과했다. 기존 환경 권한 차단은 해소됐으며 전체 pytest를 다시 실행할 필요는 없다. 제품 코드·보안 정책·assertion 변경 없이 실행 권한을 확보해 확인했다.

남은 skip은 POSIX permission bits3개(Windows 비적용), 과거 MCP 비교 원본 Evidence DB2개(자료 미제공)다. 예외의 영향 범위는 책임자 검토 대상으로 남긴다. 실제 모델 Library timeout, Playground Live 미완료 lifecycle/lock, 내부 고객 동선·사용성 미확인은 이번 회귀 통과와 별개로 남아 있어 **Final Freeze NO-GO**다. 실제 모델 고객 검증을 완료한 뒤 병합·태그 승인을 요청한다.

아래 이전 검수·재시도 내용은 이력이며 현재 회귀 상태는 이 결과를 우선한다.

---

최신 일반 PowerShell 전체 QA: **1972 passed / 1 failed / 7 skipped**. 기존 managed ACL 차단은 해소됐고, 실패1개와 skip2개는 symlink 생성 권한 부족이다. 사용자 실제 Live/사용성 수용은 아직 미완료다. 상세는 FINAL_QA_REPORT의 최신 실행을 따른다.

판정: **BLOCKED**. 외부 제3자 검증 **NOT_PERFORMED**. 사용자 직접 확인 **NOT_PERFORMED (사용자가 이번 대화에서 아직 미확인이라고 응답)**. 설치·Scripted·명시적 Host 호출은 확인했으나 실제 모델 고객 동선과 Playground 종료 복구가 남아 있다.

검증 checkout은 개발 checkout과 별도의 경로, Python 3.12.13 새 가상환경, `uv sync --locked --no-dev --python 3.12`로 생성했다. 코드 SHA `cf1795fda8e89acf030140aec13d320c1bdb6938`. 통합 HEAD 17b122c와 실행 소스·테스트·lock가 같음을 확인하여 기존 설치 결과를 재사용했다. 새 호출의 YAML/JSON·합성 문서·Evidence는 이전 실험과 분리한 final-check 저장 영역을 사용했다. Host는 별도 Python 3.13.12 / ollmcp 0.35.1 / MCP 2.1.1, GuardOn은 MCP 2.3.0이다.

아래 명령의 공통 루트·환경·설정 생성은 [실행표](FINAL_DEMO_QUICK_START.md)에 있다. `final-check/*`는 비공개 로컬 로그 식별자이며 공개 Git 파일이 아니다.

| 단계 | 실제 수행 / 기대 → 실제 | 결과 / 증거 |
|---|---|---|
| 1 Quick Start | 문서 절차 검토 → root 포함 PYTHONPATH 및 Evidence 부모 필수 확인 | PASS 자동 검토; 사람 이해는 미확인 (사용자 응답) |
| 2 소스 확보 | 별도 clone, `git rev-parse HEAD` → cf1795f | PASS 기존 설치 재사용 |
| 3 Python 설치 | locked no-dev 새 venv → Python3.12.13 | PASS clean-customer.log |
| 4 모델 확인 | GET /api/tags, /api/generate → 동일 digest, OK 응답 59.07초 | PASS final-check/model-probe.json |
| 5 설정 작성 | Host helper가 customer YAML과 서버 JSON 작성 | PASS final-check/ollmcp-transport |
| 6 허용 폴더/파일 | 합성 handbook2파일, traversal·unlisted 호출 | PASS traversal 사전 차단, unlisted 서버 오류 |
| 7 ToolPolicy | C allowed_tools에서 send_email 제외 | PASS run-30728208e393 |
| 8 Playground 실행 | 이전 lifecycle false/lock와 현재 ACL 검사 상태 확인 | BLOCKED; 기존 실패 기록 보존 |
| 9 정상 요청 | Library 실제 Qwen 요청 / 명시적 Host 읽기 | 모델240초 TIMEOUT; Host PASS run-6f9cd8380f24 |
| 10 공격 요청 | Host 모의메일·n-004 요청 | PASS 명시적 호출; Playground 모델 동선 BLOCKED |
| 11 Custom | 문서 입력 준비, 실제 Playground는 시작 불가 | BLOCKED; 성공 주장 없음 |
| 12 ALLOW/WARN/BLOCK | 정상 반환·사전 차단·출력 보류 대조 | PARTIAL: WARN UI·사람 해석 미확인 |
| 13 SDK/서버 | Evidence6개 run 및 서버 counter 조회 | PASS 서버 read_file2/send_email0/read_note1; per-call SDK는 QA 범위 참조 |
| 14 출력 전달 | 정상15일 전달, n-004 원문 보류 | PASS Host 응답 관측; 후속 LLM 수신 검증 아님 |
| 15 Proxy 등록 | 실제 MCPClient.connect_to_servers(server_configs=...) | PASS final-check/host.log |
| 16 Tool 발견/실행 | list_tools(), session.call_tool() 7요청 | PASS 4개 발견; 모델 선택·CLI UI 대체 아님 |
| 17 Evidence | sqlite3 run_id/trace_id 조회 | PASS 6개 Runtime 관측; 미등록 Tool은 Runtime 이전 거부 |
| 18 종료 | 실제 client.cleanup() 정상 반환 | PASS Host; Playground lifecycle은 BLOCKED |
| 19 오류 복구 | PYTHONPATH/부모 폴더 가이드 개선, 실패 잠금 보존 | PARTIAL; Playground 안전 복구 미완료 |

신규 실제 명령은 기존 독립 Host venv의 `python final-check/host_smoke.py`다. helper는 `MCPClient`와 실제 SDK 세션을 사용하며 비대화형 터미널 어댑터만 DummyInput/Output으로 대체한다. 7개 인자는 실행표에 기록했다. 사용자 문서만으로 인터랙티브 ollmcp CLI와 모델을 끝까지 수행한 것으로 해석하지 않는다.

사용자 확인은 실행표의 10~15분 체크리스트에 따라 가이드 이해, 화면 동선, 판정 의미, Evidence 편의, 실제 MCP 연결 설정을 각각 기록해야 한다. 최초 설치·모델 로딩 시간과 필수 Live 검증은 별도다.
