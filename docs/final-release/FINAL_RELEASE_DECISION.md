# Final Release 결정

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

**NO-GO / Draft PR #57 유지**. 외부 제3자 미수행은 변경된 기준의 자동 차단 사유가 아니다. 필수 ACL 회귀, 실제 모델 고객 동선, Playground 안전 lifecycle 및 내부 수용 완료가 남아 있다. 책임자의 병합·태그 승인은 아직 요청할 단계가 아니다.

| 조건 | 판단 | 근거 |
|---|---|---|
| 1 PR53~56 통합 | PASS | 통합 계보 유지, dev dad34f3, 원격 PR57 mergeable=true |
| 2 필수 Core/Runtime 회귀 | PARTIAL | 단일 전체1922/58 유지; ACL 재시도3pass+1error |
| 3 Gateway/Proxy 보안 | PARTIAL | 실제 Host7요청, 필수 강화 ACL/cancellation 경계 미완료 |
| 4 코드/테스트 정합 | PASS 범위내 | 제품 코드·테스트 변경 없음; 추가 문서와 실행 스크립트 |
| 5 모델/고객 핵심 동선 | NOT VERIFIED 전체 | Qwen 단독응답 성공만으로 고객 동선 승인 불가 |
| 6 Internal User Acceptance | BLOCKED | INTERNAL_USER_ACCEPTANCE_REPORT 19단계 |
| 7 Dashboard/기존 실험 보존 | PASS | dev 대비 보호 대상 diff 없음; 기존 UI13/build 재사용 |
| 8 교수님 피드백/한계 | COMPLETE 문서 검수 | 20항목 상태와 구현·집계·Live 구분 |
| 9 실행/발표 가이드 | COMPLETE 문서 | FINAL_DEMO_QUICK_START 및 기존 실험 표 |
| 10 책임자 승인 | PENDING | 승인 없는 merge/tag 없음 |

## 책임자에게 필요한 조치

1. Codex 관리형 셸이 아닌 일반 PowerShell에서 저장소 루트로 이동하여 `powershell -NoProfile -File docs/final-release/run-final-qa.ps1` 실행. 이 스크립트가 새 비공개 경로와 두 환경변수를 설정하고 전체 pytest를 한 번 실행한다. 출력된 경로의 revision.txt, worktree.txt, pytest.log, pytest.xml을 전달한다. 기존 전체 결과와 합산하지 않는다.
2. 이상적 Windows 결과는 기존1980개 중 POSIX3+원본DB2만 제외한 **1975 passed / 5 skipped / 0 failure/error**다. symlink 권한이 없으면 추가2개 skip으로1973/7이 예상되나 보안 경로 검증 미완료이므로 예외 또는 다른 호스트 검증이 필요하다. 테스트 수는 수집 결과와 대조한다.
3. ACL 실패 시 owner·상속 보호·허용 SID 확인. CodexSandboxUsers가 추가되면 보안 정책을 완화하지 말고 별도 일반 사용자 환경에서 실행한다. WinError1314는 symlink 지원 권한/환경 확인 대상이다. POSIX3은 Windows 비적용, 원본DB2는 자료 미확보로 영향 범위를 구분하여 책임자가 예외 여부를 판단한다. ACL51 및 핵심 Live 미검증을 단순 비적용으로 예외 처리하지 않는다.
4. 이전 Playground lifecycle false와 lock를 유지한 상태에서 실제 관련 프로세스 종료·기록 보존을 검토한다. 현재 자동 진단에서 이전 Python/MCP 잔여 프로세스는 발견되지 않았지만 이것이 과거 cleanup 성공의 증거는 아니다. 복구 절차가 확립되기 전 Live를 재개하지 않는다. 다른 LOCALAPPDATA로 우회하지 않는다.
5. 내부 사용자 체크리스트와 Live 정상/공격/Custom/종료를 완료한 후 같은 SHA 결과를 검토하여 dev merge와 새 Final tag를 승인한다. 현재 GitHub의 기술적 merge 가능 상태는 Release 승인과 다르다.

원본 실험 DB 제공 여부, Windows 비적용 및 symlink 별도 검증 정책은 책임자 결정 사항이다. 기존 freeze tag와 main/dev는 변경하지 않는다. 공개 웹/backend 배포·과금·새 모델 다운로드는 수행하지 않았다.
