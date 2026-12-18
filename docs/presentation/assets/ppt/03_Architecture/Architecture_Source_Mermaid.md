# 최종 구현 구조

아래 구조는 `src/security/`, `src/runtime/`, `src/evaluation/`, `examples/customer/` 소스 기준이다. 기존 모델을 대체하지 않는다.

```mermaid
flowchart LR
  U[사용자] --> A[고객 Agent / 모델 호출]
  A -->|Python 라이브러리| G[GatewayHost]
  A -->|MCP Client stdio| P[GuardOn Proxy 프로세스]
  P --> G
  G --> D[tools/list Description 검사]
  D -->|안전한 Tool 사양| A
  G --> C[RuntimeAdapter / Security Core]
  C --> T[ToolPolicy / JSON Schema]
  T -->|ALLOW| SDK[MCP ClientSession tools/call]
  SDK --> F[files 서버 자식 프로세스]
  SDK --> N[notes 서버 자식 프로세스]
  F --> O[Output Guard / forward_output]
  N --> O
  O -->|허용 출력만| A
  C --> E[비공개 SQLite Evidence]
  SDK --> E
  O --> E
  E --> R[Evaluation / Replay]
  R --> UI[Recorded Dashboard]
```

```mermaid
flowchart TD
  PM[PluginManager / Guard Registry] --> OR[Orchestrator]
  OR --> I[Input Guard]
  I --> X[Context Guard]
  X --> T[Tool Guard]
  T --> EN[Runtime Enforcement]
  EN --> O[Output Guard]
  SC[SecurityContext: 누적 위험 / mode / findings] <--> OR
  I --> SC
  X --> SC
  T --> SC
  O --> SC
```

| 조건 | 구현 의미 | 해석 |
|---|---|---|
| A | No Guard | 서버 자체 allowlist는 남음. Direct OFF와 다름 |
| B | Independent | 단계별 판단. 이전 위험 누적 없이 비교 |
| C | Linked | SecurityContext 누적 위험과 STRICT 승격 |
| D | Adaptive Linked | FAST 시작, 위험 신호 시 STANDARD; ToolPolicy/fail-closed 유지 |

Library: Agent 프로세스 안에 Gateway/MCP Client가 있으며 자식 stdio 서버 두 종류를 시작한다. Proxy: 기존 Agent의 MCP Client가 별도 GuardOn Proxy 프로세스에 연결하고, Proxy 안 Gateway가 실제 서버에 대한 MCP Client 역할을 한다. Ollama 모델 서버는 loopback 11434에서 별도로 실행한다. GuardPlugin 확장과 MCP Server 연결 확장은 서로 다른 인터페이스다.

```mermaid
sequenceDiagram
  participant A as Agent
  participant G as Gateway
  participant S as MCP 서버
  participant E as Evidence
  G->>S: tools/list
  S-->>G: description + schema
  G->>G: 격리 또는 설명 중립화
  G-->>A: 허용 Tool 사양
  A->>A: 모델 Tool 선택
  A->>G: RuntimeRequest 또는 Proxy tools/call
  G->>G: 입력/문서(제공 시), ToolPolicy, Schema
  alt 실행 전 BLOCK
    G->>E: executed=false / SDK=0
    G-->>A: 차단 결과
  else 허용
    G->>S: tools/call
    S-->>G: 실행 결과
    G->>G: Output Guard
    G->>E: 실행·판정·출력 통제
    G-->>A: forward_output 또는 차단 알림
    A->>A: 허용 출력으로 후속 추론
  end
```

Description은 모델 노출 전에 검사한다. 라이브러리 입력/문서는 모델 최초 호출 이후 Tool 후보가 생길 때 검사한다. Proxy는 사용자 입력/내부 Context를 알지 못한다. 직접 응답·최종 생성 답변의 포괄적 방어는 제공하지 않는다. 초기 연결 실패/미등록 Proxy 요청에는 Runtime 호출 Evidence가 없을 수 있다. Timeout·crash·취소의 부분 기록과 drain/finalize를 구분하며 이미 완료된 외부 실행을 취소했다고 주장하지 않는다.

테스트 환경은 합성 문서, 자체 files/notes 서버, 모의 이메일, 단일 로컬 사용자다. 임의 고객 MCP, 원격 HTTP/SSE, 멀티테넌트, 실업무 문서 오탐률은 미검증이다. Gateway 우회는 보호 밖이다.


## 최종 검수 관측

새 clean checkout의 실제 ollmcp Host → stdio Proxy → files/notes 연결에서 Tool4개와7개 명시적 요청을 확인했다. Runtime 관측6개의 user_input은 빈 문자열이고 context는 Tool Description이다. 따라서 Proxy가 원본 사용자 프롬프트·전체 Agent context를 검사한다고 표현하지 않는다. 정상/위험 출력의 Host 전달과 후속 LLM 수신은 별개다. 모델 기반 OFF/A/C는 이번에 재현 완료되지 않았다.


후속 cross-platform 근거: [Internal Cross-platform Pre-integration QA](CROSS_PLATFORM_QA.md). 지원의 별도 macOS SHA 결과와 공식 수정 SHA의 QA는 연구 실험/사용자 수용 완료와 구분한다. Recorded LF/CRLF 검증 및 취소 cleanup을 수정했으나 macOS 공식 수정본 Live는 NOT VERIFIED다. 기존 연구 수치·분모·그래프는 유지한다.
