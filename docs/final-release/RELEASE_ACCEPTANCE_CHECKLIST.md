# Release Acceptance Gate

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
