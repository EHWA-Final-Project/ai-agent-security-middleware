# 문서 찾아보기

현재 코드의 출발점은 [프로젝트 README](../README.md)와 [저장소 길잡이](REPOSITORY_GUIDE.md)입니다. 문서 제목의 `Final`은 작성 당시 단계의 이름이며, 항상 최신 상태를 뜻하지는 않습니다.

## 처음 사용하는 사람

| 필요한 내용 | 문서 |
|---|---|
| 폴더별 역할 | [저장소 길잡이](REPOSITORY_GUIDE.md) |
| 구현 구조와 보호 경계 | [최종 아키텍처](final-release/FINAL_ARCHITECTURE.md) |
| 설치·Library·Proxy | [고객 Quick Start](final-release/CUSTOMER_QUICK_START.md) |
| 웹 화면 실행 | [프런트엔드 README](../presentation-ui/README.md) |
| 위협 모델 | [THREAT_MODEL](THREAT_MODEL.md) |

## 실험과 검증 근거

- [실험별 수치·분모·출처](final-release/EXPERIMENT_EVIDENCE_MATRIX.md)
- [최종 엔진 QA 기록](final-release/FINAL_QA_REPORT.md): 해당 실행 SHA의 결과.
- [발표 Freeze 기준](final-release/PRESENTATION_FREEZE.md): Strict Final Release와 구분.
- [외부 MCP 결과](EXTERNAL_MCP_EVALUATION_RESULTS.md), [재현 조건](EXTERNAL_MCP_EVALUATION_REPRODUCIBILITY.md)
- [추가 Agent 실험](additional-agent-evaluation-20261207/), [추가 평가 설계](final-enhancement-20261201/)

## 과거 단계의 기록

`CONTEST_*`, `MCP_SPRINT*`, `JS02_*`는 해당 시점의 개발·평가 기록입니다. 루트의 `FINAL_*`, `PRESENTATION_DEMO.md`, `REACT_DASHBOARD_HANDOFF.md`, `DASHBOARD_REDESIGN.md`도 각 단계의 인계·UI 변경 기록입니다. 이전 명령이나 브랜치 이름이 남아 있을 수 있으므로 현재 설치에는 위의 고객 가이드와 프로젝트 README를 사용하세요.

원문 수치와 시점별 판단을 보존하기 위해 과거 보고서는 삭제하거나 최신 결과로 덮어쓰지 않습니다. `portal/`의 검토 문서는 당시 승인 대기 상태를 설명할 수 있으며, 실제 배포는 연결된 PR과 Pages 실행 이력에서 확인합니다.

## 저장소 운영

- [팀 작업 규칙](TEAM_WORKFLOW.md)
- [브랜치 정리 기록](maintenance/BRANCH_CLEANUP.md)

Presentation Freeze는 확정됐으며 Strict Final Release는 NO-GO입니다. main 통합과 사이트 공개가 미완료 Live 검증을 대신하지는 않습니다.
