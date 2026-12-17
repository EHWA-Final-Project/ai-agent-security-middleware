# GuardOn 최종 Release Candidate 인수인계

검수일: 2026-12-17 (KST). 목표는 기존 Agent를 교체하지 않고 Agent–MCP 실행 경계를 보호하는 통합본의 재현성 검증이다. 이 디렉터리는 11월 Freeze 문서를 대체 삭제하지 않고 12월 통합 상태를 별도로 기록한다.

**Final Freeze 미승인. 독립 사용자 수용 검증: PENDING_EXTERNAL_ACCEPTANCE.** 자동화 테스트와 개발자 Live 재현은 제3자 사용자 검증을 대신하지 않는다.

| 문서 | 용도 |
|---|---|
| [통합 보고](FINAL_INTEGRATION_REPORT.md) | 기준 SHA, PR 의존 관계, 변경·보존 범위 |
| [QA](FINAL_QA_REPORT.md) | 현재 실행 결과 및 환경 제한 |
| [Release Gate](RELEASE_ACCEPTANCE_CHECKLIST.md) | GO 여부 및 승인 기준 |
| [고객 시작](CUSTOMER_QUICK_START.md) | 설치, 라이브러리, Proxy, Playground |
| [독립 사용자 검증](INDEPENDENT_USER_VALIDATION.md) | 신규 사용자 기록 양식 |
| [교수님 피드백](PROFESSOR_FEEDBACK_MATRIX.md) | 7개 이전 + 13개 최근 요구사항 |
| [구조](FINAL_ARCHITECTURE.md) | 실행 위치, 보안 경계, Mermaid 원본 |
| [실험 근거](EXPERIMENT_EVIDENCE_MATRIX.md) | 분모·출처·라이선스·비교 범위 |
| [주장 및 한계](CLAIMS_AND_LIMITATIONS.md) | 발표 가능한 표현 |
| [발표 인계](PRESENTATION_HANDOFF.md) | 슬라이드·그래프·Q&A |
| [시연 계획](DEMO_AND_VIDEO_PLAN.md) | Live/Recorded 전환 원칙 |
| [Manifest](RELEASE_MANIFEST.json) | 기계 판독 가능한 현재 Gate |

비공개 DB, 모델 원문, 첨부 PDF/ZIP은 Git에 추가하지 않는다. 원본 첨부는 로컬에 보존하고 공개 가능한 파일명·해시·집계만 참조한다.
