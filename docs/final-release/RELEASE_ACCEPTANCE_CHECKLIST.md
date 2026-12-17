# Release Acceptance Gate

## 확정된 최신 전체 회귀 결과

**1975 passed / 5 skipped / 0 failed / 0 errors**, 총1980개. 사용자 관리자 PowerShell의 단일 전체 실행이며 검증 SHA는 `8dbceacad661dbf463c0f762a3a50e66d0482ac6`다. XML1045.239초, 콘솔1045.37초(17분25초), exit0. XML·revision·종료 코드 확인 완료. 이전 실행과 합산하지 않는다.

엄격 ACL, private directory, 강화 Gateway lifecycle/cancellation/Evidence 회귀와 심볼릭 링크 관련 테스트가 모두 통과했다. 기존 환경 권한 차단은 해소됐으며 전체 pytest를 다시 실행할 필요는 없다. 제품 코드·보안 정책·assertion 변경 없이 실행 권한을 확보해 확인했다.

남은 skip은 POSIX permission bits3개(Windows 비적용), 과거 MCP 비교 원본 Evidence DB2개(자료 미제공)다. 예외의 영향 범위는 책임자 검토 대상으로 남긴다. 실제 모델 Library timeout, Playground Live 미완료 lifecycle/lock, 내부 고객 동선·사용성 미확인은 이번 회귀 통과와 별개로 남아 있어 **Final Freeze NO-GO**다. 실제 모델 고객 검증을 완료한 뒤 병합·태그 승인을 요청한다.

아래 이전 검수·재시도 내용은 이력이며 현재 회귀 상태는 이 결과를 우선한다.

---

최신 일반 PowerShell 전체 QA: **1972 passed / 1 failed / 7 skipped**. 기존 managed ACL 차단은 해소됐고, 실패1개와 skip2개는 symlink 생성 권한 부족이다. 사용자 실제 Live/사용성 수용은 아직 미완료다. 상세는 FINAL_QA_REPORT의 최신 실행을 따른다.

| Gate | 통과 기준 | 현재 판단 원칙 |
|---|---|---|
| 1 Integration | 네 PR 포함, 충돌 해결, 계약·기존 화면 보존 | 로컬 통합 확인; 원격 merge 별도 |
| 2 Regression | 단일 코드 SHA의 전체 테스트, 오류/skip 사유 | FINAL_QA_REPORT 및 manifest 참조 |
| 3 Live | 모델·Gateway·Playground·Library·Proxy·Evidence 실제 실행 | 과거 인계 Live와 이번 RC Live 구분; 미완료가 있으면 PASS 금지 |
| 4 Research | 피드백 20항목, 분모·연구범위·출처 검수 | 공개 요약과 첨부 산술 검수 범위만 인정; 비공개 원본 재실행 미주장 |
| 5 Customer Acceptance | 새 환경 설치와 내부 사용자 19단계 결과 | **INTERNAL_ACCEPTANCE_BLOCKED; external NOT_PERFORMED** |
| 6 Final Freeze | Gate1~5 통과 및 PM/팀 최종 승인 | **PENDING_APPROVAL**, tag 생성/이동 없음 |

최종 승인자는 코드 SHA, QA 기록, 고객 검증 결과를 함께 검토한다. 테스트 실패·Live 미완료·내부 핵심 사용자 동선 미검증 중 하나라도 남으면 Final Freeze GO로 표시하지 않는다. 기존 tag를 옮기지 않으며 새 RC/final tag는 승인 이후 결정한다.


## 기준 변경 (책임자 요청)

Gate5는 이제 외부 독립 사용자13단계 대신 **내부 clean 환경19단계**다. 외부 NOT_PERFORMED만으로 NO-GO 처리하지 않는다. 자동 실행 PASS와 사용자 직접 확인 PENDING은 구분한다. 현재 NO-GO의 이유는 필수 ACL·Live·Playground lifecycle 및 내부 핵심 동선 미완료다. 상세10조건은 FINAL_RELEASE_DECISION.md가 최신 기준이다.
