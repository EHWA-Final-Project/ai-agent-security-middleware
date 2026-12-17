# 발표 제작 인수인계

발표 순서: 문제 정의 → 초기 피드백 → 실행 경계 아키텍처 → B/C 연계 차이 → Threshold 원인 → Adaptive D 범위 → 별도 외부 평가 → 고객 Library/Proxy → ollmcp OFF/A/C → 최신 QA와 미완료 Gate.

| 슬라이드 / 자료 | 근거 |
|---|---|
| 연구 문제와 범위 | CLAIMS_AND_LIMITATIONS.md, ../THREAT_MODEL.md |
| 전체 구조 및 두 고객 방식 | FINAL_ARCHITECTURE.md Mermaid 편집 원본 |
| Threshold와 정상 부작용 | ../CONTEST_EVALUATION_SUMMARY.md §4; 0.80 누적위험, 고Threshold STRICT 구분 |
| 최신 Core 속도 | 첨부 Gateway_Diagrams/core_latency/core_latency_summary.json; default 이득 없음도 표시 |
| 기존 48회 | reports/external_mcp_actual; 완료 41, timeout 5, 오류 2 |
| 추가 48회 | 첨부 Playground phase6b-report; 완료 38, timeout 10 |
| 추가 Agent | ../additional-agent-evaluation-20261207/evaluation/graphs PNG/SVG 5종 |
| 고객 실행 | CUSTOMER_QUICK_START.md 및 실제 QA 기록 |
| 최종 상태 | FINAL_QA_REPORT.md, RELEASE_MANIFEST.json |

숫자는 EXPERIMENT_EVIDENCE_MATRIX의 분자·분모·범위를 함께 표시한다. 과거 11월 '최종' 문서는 당시 Freeze 이력이며 이번 검증과 섞지 않는다. 새 사이트·PPT·포스터는 이번 단계에서 배포하지 않았다. 향후 소개 사이트는 Recorded 체험, 로컬 설치, 현장 Live를 구분한다. QR만으로 Proxy가 설치되는 것처럼 안내하지 않는다.

예상 Q&A: 왜 MCP 연결만으로 충분하지 않은가(정책 집행·연계·Evidence가 차별점), 왜 C가 더 차단하는가(누적 위험/STRICT와 조건 통제), D가 무엇을 생략하는가(필수 정책 유지), 왜 과제 실패가 있는가(격리와 가용성 tradeoff), 왜 ASR 0%가 아닌가(미판정·소표본), Jailbreak는 해결했는가(탐색적 0/10 탐지), 실제 메일을 막았는가(모의 실행), 독립 사용자가 설치했는가(NOT_PERFORMED; 내부 수용 기준으로 변경).


## 제작 단계 시작점

촬영 장면·복사 가능한 Windows 명령·교수님용8종 합성 요청·MCP 설정·QR 후보는 FINAL_DEMO_QUICK_START.md를 사용한다. 연구 수치는 EXPERIMENT_EVIDENCE_MATRIX의 원래 분모를 유지한다. 현재 Freeze NO-GO이므로 'Final Release 완료' 표시를 붙이지 않는다. 별도 웹사이트·영상·PPT 구현은 다음 단계다.


후속 cross-platform 근거: [Internal Cross-platform Pre-integration QA](CROSS_PLATFORM_QA.md). 지원의 별도 macOS SHA 결과와 공식 수정 SHA의 QA는 연구 실험/사용자 수용 완료와 구분한다. Recorded LF/CRLF 검증 및 취소 cleanup을 수정했으나 macOS 공식 수정본 Live는 NOT VERIFIED다. 기존 연구 수치·분모·그래프는 유지한다.
