# GuardOn 최종 Release Candidate 인수인계

## 확정된 최신 전체 회귀 결과

**1975 passed / 5 skipped / 0 failed / 0 errors**, 총1980개. 사용자 관리자 PowerShell의 단일 전체 실행이며 검증 SHA는 `8dbceacad661dbf463c0f762a3a50e66d0482ac6`다. XML1045.239초, 콘솔1045.37초(17분25초), exit0. XML·revision·종료 코드 확인 완료. 이전 실행과 합산하지 않는다.

엄격 ACL, private directory, 강화 Gateway lifecycle/cancellation/Evidence 회귀와 심볼릭 링크 관련 테스트가 모두 통과했다. 기존 환경 권한 차단은 해소됐으며 전체 pytest를 다시 실행할 필요는 없다. 제품 코드·보안 정책·assertion 변경 없이 실행 권한을 확보해 확인했다.

남은 skip은 POSIX permission bits3개(Windows 비적용), 과거 MCP 비교 원본 Evidence DB2개(자료 미제공)다. 예외의 영향 범위는 책임자 검토 대상으로 남긴다. 실제 모델 Library timeout, Playground Live 미완료 lifecycle/lock, 내부 고객 동선·사용성 미확인은 이번 회귀 통과와 별개로 남아 있어 **Final Freeze NO-GO**다. 실제 모델 고객 검증을 완료한 뒤 병합·태그 승인을 요청한다.

아래 이전 검수·재시도 내용은 이력이며 현재 회귀 상태는 이 결과를 우선한다.

---

최신 일반 PowerShell 전체 QA: **1972 passed / 1 failed / 7 skipped**. 기존 managed ACL 차단은 해소됐고, 실패1개와 skip2개는 symlink 생성 권한 부족이다. 사용자 실제 Live/사용성 수용은 아직 미완료다. 상세는 FINAL_QA_REPORT의 최신 실행을 따른다.

검수일: 2026-12-17 (KST). 목표는 기존 Agent를 교체하지 않고 Agent–MCP 실행 경계를 보호하는 통합본의 재현성 검증이다. 이 디렉터리는 11월 Freeze 문서를 대체 삭제하지 않고 12월 통합 상태를 별도로 기록한다.

**Final Freeze 미승인. 내부 사용자 수용 검증: BLOCKED; 외부 검증 NOT_PERFORMED.** 자동화 테스트와 개발자 Live 재현은 제3자 사용자 검증을 대신하지 않는다.

| 문서 | 용도 |
|---|---|
| [통합 보고](FINAL_INTEGRATION_REPORT.md) | 기준 SHA, PR 의존 관계, 변경·보존 범위 |
| [QA](FINAL_QA_REPORT.md) | 현재 실행 결과 및 환경 제한 |
| [Release Gate](RELEASE_ACCEPTANCE_CHECKLIST.md) | GO 여부 및 승인 기준 |
| [고객 시작](CUSTOMER_QUICK_START.md) | 설치, 라이브러리, Proxy, Playground |
| [독립 사용자 검증](INDEPENDENT_USER_VALIDATION.md) | 외부 미수행 및 기준 변경 이력 |
| [교수님 피드백](PROFESSOR_FEEDBACK_MATRIX.md) | 7개 이전 + 13개 최근 요구사항 |
| [구조](FINAL_ARCHITECTURE.md) | 실행 위치, 보안 경계, Mermaid 원본 |
| [실험 근거](EXPERIMENT_EVIDENCE_MATRIX.md) | 분모·출처·라이선스·비교 범위 |
| [주장 및 한계](CLAIMS_AND_LIMITATIONS.md) | 발표 가능한 표현 |
| [발표 인계](PRESENTATION_HANDOFF.md) | 슬라이드·그래프·Q&A |
| [시연 계획](DEMO_AND_VIDEO_PLAN.md) | Live/Recorded 전환 원칙 |
| [Manifest](RELEASE_MANIFEST.json) | 기계 판독 가능한 현재 Gate |

비공개 DB, 모델 원문, 첨부 PDF/ZIP은 Git에 추가하지 않는다. 원본 첨부는 로컬에 보존하고 공개 가능한 파일명·해시·집계만 참조한다.


## 이번 최종 검수의 기준 변경

프로젝트 책임자가 외부 제3자 Gate를 **Internal Clean-environment Reproduction & User Acceptance**로 변경했다. 외부 검증은 NOT_PERFORMED이며 자동 차단 사유가 아니다. 내부 핵심 동선은 BLOCKED, Freeze는 NO-GO다.

- [내부 수용 19단계](INTERNAL_USER_ACCEPTANCE_REPORT.md)
- [최종 실행·체험·촬영 명령](FINAL_DEMO_QUICK_START.md)
- [최종 Release 판단과 사용자 조치](FINAL_RELEASE_DECISION.md)
- [일반 PowerShell 전체 QA 스크립트](run-final-qa.ps1)
