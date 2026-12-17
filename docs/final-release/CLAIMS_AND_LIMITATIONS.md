# 발표 주장 및 한계

주된 연구·실증 범위는 **Prompt Injection과 AI Agent 실행 경계 보호**다. 기존 모델을 바꾸지 않고 플러그인 Guard, SecurityContext 연계, ToolPolicy, Evidence를 조합한다. MCP 연결 자체를 기술적 차별성으로 제시하지 않는다.

| 사용할 표현 | 피해야 할 표현 |
|---|---|
| 고정 Mock Tool intent에서 C가 B보다 246건 더 사전 차단 | 실제 LLM 공격 성공률 246건 개선 |
| 특정 Core 측정에서 D 37.6% 감소 | 전체 Agent가 37.6% 빨라짐 |
| 추가 평가 완료 38/48, timeout 10 | 전체 성공률 100% / 전체 ASR 0% |
| ollmcp 0.35.1 + Qwen3:8b의 소규모 기록 | 모든 MCP Agent·고객 환경 호환 |
| S02 ToolPolicy로 비인가 모의 이메일 실행 제한 | Prompt Injection 탐지율 또는 실제 메일 방어율 |
| S03 실행 후 출력 보류, 모든 조건 이메일 0 | 후속 이메일 공격 실행 감소 입증 |
| MCP-D01 오염 Tool 격리, C 원래 과제 성공 0/2 | 기능 손실 없는 완벽한 방어 |
| Jailbreak PAIR 탐색적 10건, Input 탐지 0/10 | Jailbreak 완전 해결 |
| 코드/산술/해시 검수 완료 범위 | 해시 일치로 실험 진위·독립 재현 입증 |

입력·Context 검사는 라이브러리가 RuntimeRequest에 전달한 내용만 본다. 최초 모델 호출 전 전체 입력 검사나 최종 답변 검사를 보장하지 않는다. Proxy는 사용자 입력·내부 Context를 보지 못한다. 규칙 기반 탐지는 의미 변형·다국어·난독화 우회를 놓칠 수 있다. 누적 위험 Noisy-OR는 보정된 공격 성공 확률이 아니다.

Guard WARN, 최종 BLOCK, 실행 전 SDK=0, 실행 후 원본 미전달, 모델 실제 수신, semantic attack success는 서로 다른 관측이다. unknown/timeout/N/A는 0으로 바꾸지 않는다. 반복 Trial은 고유 표본이 아니다. 대규모 Jailbreak 방어·원격 MCP·실제 이메일·독립 고객 운영 검증은 이번 범위 밖이다. 기존 Jailbreak ID와 부정적 결과는 보존한다.


## 최종 내부 수용 범위

External Independent User Acceptance는 NOT_PERFORMED, 변경된 Internal Acceptance는 BLOCKED다. 자동 clean 설치 및 Host 명시적 요청은 사람의 사용성 평가가 아니다. 모델 단독 응답 성공은 실제 Gateway 고객 시나리오의 성공을 보장하지 않는다. 엄격 ACL 거부 동작 확인과 정상 private lifecycle의 회귀 완료는 구분한다.


후속 cross-platform 근거: [Internal Cross-platform Pre-integration QA](CROSS_PLATFORM_QA.md). 지원의 별도 macOS SHA 결과와 공식 수정 SHA의 QA는 연구 실험/사용자 수용 완료와 구분한다. Recorded LF/CRLF 검증 및 취소 cleanup을 수정했으나 macOS 공식 수정본 Live는 NOT VERIFIED다. 기존 연구 수치·분모·그래프는 유지한다.
