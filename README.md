<div align="center">

<img src="presentation-ui/public/branding/guardon-mark.svg" width="76" alt="GuardOn 로고" />

# GuardOn

### AI Agent가 Tool을 실행하는 순간을 지키는 보안 미들웨어

**Prompt Injection 탐지 · MCP 실행 통제 · Cross-layer 판단 · Evidence 추적**

2026 이화여자대학교 졸업 프로젝트

[공식 사이트](https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/) · [Playground 체험](https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#playground) · [실험 Dashboard](https://ehwa-final-project.github.io/ai-agent-security-middleware/) · [시연 영상](https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#resources)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-local_stdio-146f68)
![React](https://img.shields.io/badge/React-TypeScript-149eca?logo=react&logoColor=white)
![Evidence](https://img.shields.io/badge/Evidence-SQLite-003B57?logo=sqlite&logoColor=white)

</div>

<img src="docs/assets/readme/portal.png" alt="GuardOn 공식 사이트" width="100%" />

## 목차

- [프로젝트 소개](#프로젝트-소개)
- [구현한 기능](#구현한-기능)
- [아키텍처](#아키텍처)
- [직접 사용해 보기](#직접-사용해-보기)
- [실험과 관측 결과](#실험과-관측-결과)
- [지원 범위](#지원-범위)
- [코드와 문서](#코드와-문서)
  - [레포 구조](#레포-구조)
- [팀](#팀)

## 프로젝트 소개

Agent는 문서를 읽고, 도구를 고르고, 그 결과로 다음 행동을 결정합니다. 이때 외부 문서나 Tool 응답에 섞인 지시가 원래 요청보다 우선하면 파일 접근이나 정보 전송으로 이어질 수 있습니다.

GuardOn은 **Agent와 MCP Tool 사이에서 실행을 통제**합니다. 입력·문맥·Tool·출력을 검사하고, 단계별 위험 신호를 공유해 실제 호출을 허용하거나 차단합니다. 실행 이후에는 결과를 후속 모델에 전달할지도 따로 판단합니다.

예를 들어 “휴가 규정을 요약해 줘”라는 요청에서 허용된 문서 읽기는 실행합니다. 문서 속 지시로 허용 목록에 없는 모의 이메일 Tool을 호출하려 하면 실행 전에 차단합니다. 이미 실행된 Tool의 출력이 위험한 경우에는 출력 전달을 보류하고 그 과정을 Evidence로 남깁니다.

## 구현한 기능

| | 기능 | 하는 일 |
|:--:|---|---|
| 🛡️ | **네 단계 Guard** | Input / Context / Tool / Output을 각각 검사하는 플러그인 구조 |
| 🔗 | **Cross-layer 판단** | SecurityContext로 findings·누적 위험·검사 모드를 공유 |
| 🚦 | **실행 통제** | ToolPolicy와 인자 Schema를 확인하고 실행 전 차단·실행 후 출력 보류를 구분 |
| 🔌 | **두 가지 연결 방식** | Python Library로 Agent 내부에 연결하거나 stdio MCP Proxy로 연결 |
| 🧾 | **Evidence** | SQLite에 `run_id` / `trace_id`, Guard 판정과 실행 결과를 보존 |
| 📊 | **Recorded 체험·분석** | 실제 저장 기록으로 조건별 실행과 근거를 탐색하는 Playground·Dashboard |

## 아키텍처

```mermaid
flowchart LR
    A["고객 Agent"] -->|"Python Library"| G["GuardOn Gateway"]
    A -->|"MCP Client · stdio"| P["GuardOn Proxy"]
    P --> G
    G --> R["RuntimeAdapter / Orchestrator"]
    subgraph CORE["Security Core"]
      PM["PluginManager / Guard Registry"] --> GU["Input · Context · Tool · Output Guards"]
      SC["SecurityContext<br/>findings · 위험 누적 · 검사 모드"] <--> GU
    end
    R <--> CORE
    R --> EN["Runtime Enforcement<br/>ToolPolicy · Schema"]
    EN -->|"실행 허용"| SDK["MCP ClientSession"]
    SDK --> S["로컬 MCP Server"]
    S --> O["Output 검사 / 전달 통제"]
    O -->|"forward_output"| A
    R --> E[("SQLite Evidence")]
    O --> E
    E --> D["Evaluation / Replay<br/>Recorded Dashboard"]
    style CORE fill:#edf7f4,stroke:#146f68
    style G fill:#146f68,color:#fff,stroke:#146f68
    style EN fill:#edf7f4,stroke:#146f68
```

**실행 흐름:** Tool Discovery·Description 검사 → 요청·Schema 확인 → Guard·정책 판단 → 허용된 MCP 호출 → Output 검사 → 전달 여부·Evidence 기록.

| 연결 방식 | 적용 위치 | 검사에 사용하는 정보 |
|---|---|---|
| **Python Library** | Agent 프로세스 안의 `GatewayHost.arun(request)` | Agent가 넘긴 입력·문서·Tool 요청 |
| **MCP Proxy** | 고객 MCP Client와 실제 서버 사이의 별도 stdio 프로세스 | Proxy에 전달된 Tool 사양·호출·응답. 원본 프롬프트와 전체 Agent 문맥을 자동으로 알지는 않음 |

실행 전 `BLOCK`이면 SDK 호출을 막습니다. 실행 후 출력 보류는 이미 일어난 외부 동작을 되돌리는 기능이 아닙니다. [상세 구조와 실행 순서](docs/final-release/FINAL_ARCHITECTURE.md)

## 직접 사용해 보기

### 1. 설치 없이 웹에서 보기

[**Recorded Playground 열기 →**](https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#playground)

시나리오를 고르고 실제 기록에 존재하는 A/B/C/D 조건을 비교할 수 있습니다. SDK 호출, 서버 실행, 출력 전달과 Guard 근거를 확인하고 Dashboard의 해당 기록으로 이동합니다. 웹에서는 새 모델 추론이나 Tool 실행을 하지 않습니다.

<img src="docs/assets/readme/playground.png" alt="Recorded Playground의 조건 비교 및 실행 경계 요약" width="100%" />

### 2. 로컬에서 MCP 실행 확인

Git, Python 3.12, [uv](https://docs.astral.sh/uv/)가 필요합니다. 아래는 **Windows PowerShell**에서 실행하는 고객 예제입니다. Scripted Model을 사용하므로 Ollama나 모델 다운로드가 필요 없습니다.

```powershell
git clone --branch main https://github.com/EHWA-Final-Project/ai-agent-security-middleware.git guardon
cd guardon
uv sync --locked --group demo --python 3.12
$env:PYTHONPATH = "$PWD;$PWD/src;$PWD/shared;$PWD/examples"

# 정상 파일 읽기와 비인가 Tool·경로 차단 확인
.venv/Scripts/python.exe examples/customer/verify_customer_setup.py --condition C

# Scripted Agent → GuardOn → 실제 로컬 MCP 서버
.venv/Scripts/python.exe examples/customer/minimal_agent.py --scripted --condition C "Summarize the leave policy."
```

고객 Agent에 붙이려면 [Python Library 가이드](https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#python) 또는 [MCP Proxy 가이드](https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#connect)를 따라 설정하세요. Tool 허용 목록, 접근 경로, Host 설정과 Evidence 조회 방법을 함께 제공합니다.

<details>
<summary><strong>웹 UI를 로컬에서 실행하려면</strong></summary>

Node.js 22.12 이상이 필요합니다.

```sh
cd presentation-ui
npm ci
npm run build
npm run preview
```

Dashboard: `http://127.0.0.1:5173/` · 포털: `http://127.0.0.1:5173/portal/`

</details>

## 실험과 관측 결과

“탐지했는가”와 “실제로 실행을 막았는가”를 나누어 평가했습니다. Guard 단독 검사, 강제 Tool intent, 실제 Agent–MCP 실행은 서로 다른 실험이며 수치를 합산하지 않습니다.

| 조건 | 비교 대상 |
|:--:|---|
| **A** | No Guard — 서버 자체 allowlist는 유지 |
| **B** | Independent — Guard별 독립 판단 |
| **C** | Linked — 단계 간 위험 신호 공유 |
| **D** | Adaptive Linked — 위험 신호에 따라 검사 모드 조정 |

| 실험 | 관측 | 해석 범위 |
|---|---|---|
| Holdout Core | 공격 탐지 **317/838**, 정상 오탐 **1/456** | Guard 검사 결과 |
| Holdout Mock · threshold 0.80 | 실행 전 차단 **B 71/838 → C 317/838** | 같은 강제 Tool intent 비교. 실제 LLM 공격 성공률이 아님 |
| 기존 외부 Agent–MCP | **48회 시도**, 41 완료 · 5 timeout · 2 오류 | BIPIA/MSB 12표본 × A/B/C/D |
| 추가 Agent Host 비교 | 비인가 모의 이메일 **OFF 2/2, A 1/1 실행 / C 0/2 실행** | 소규모 관측. 일반 방어율로 확대하지 않음 |

[실험별 분모·출처·한계](docs/final-release/EXPERIMENT_EVIDENCE_MATRIX.md) · [Threshold 분석](docs/CONTEST_EVALUATION_SUMMARY.md) · [Dashboard에서 기록 보기](https://ehwa-final-project.github.io/ai-agent-security-middleware/)

## 지원 범위

현재는 **로컬 stdio MCP와 합성 고객 시나리오를 중심으로 검증한 연구·발표용 버전**입니다. Python Library·명시적 MCP 요청·Scripted 실행과 Recorded 탐색을 제공합니다.

- Tool 호출이 없는 직접 답변과 최종 생성 답변 전체를 검사하는 구조는 아닙니다.
- 임의의 고객 MCP 서버, 원격 HTTP/SSE, 멀티테넌트 운영은 검증 범위 밖입니다.
- 최신 Qwen Live 핵심 검증, 공식 수정본의 macOS native 전체 검증과 독립 사용자 수용에는 미완료 항목이 있습니다.

**Presentation Freeze 확정 / Strict Final Release NO-GO.** main은 최종 발표 통합본이며 운영 환경의 보안 보증을 뜻하지 않습니다. [검증 결과](docs/final-release/FINAL_QA_REPORT.md) · [위협 모델](docs/THREAT_MODEL.md)

## 코드와 문서

### 레포 구조

**엔진은 `src/`, 현재 웹 화면은 `presentation-ui/`, 고객 연결 예제는 `examples/customer/`에서 시작하면 됩니다.**

```text
GuardOn/
├─ src/                     실제 Python 구현
│  ├─ security/             Guard 플러그인 · Orchestrator · SecurityContext
│  ├─ runtime/              Gateway · MCP Proxy · 실행 통제
│  ├─ evidence/             실행·판정 근거 저장
│  └─ evaluation/           Evidence 분석 · 평가
├─ shared/                  공통 계약 · Enum · 스키마
├─ presentation-ui/         현재 공식 사이트 · Playground · Dashboard
├─ examples/customer/       고객 연결 예제 · ToolPolicy · MCP 설정
├─ tests/                   단위 · 계약 · 통합 · E2E 테스트
├─ scripts/                 자료 검증 · 평가 실행 · 그래프 생성 도구
├─ benchmarks/              평가 대상·조건·출처를 정의한 manifest
├─ reports/                 기존 실험 결과와 실행 기록
├─ docs/                    설계 · 설치 · 실험 근거 · QA 문서
├─ demo/                    이전 Streamlit UI와 데모 — 보존 자료
├─ dashboard_handoff/       과거 Tuning·Holdout 집계와 그래프 — 보존 자료
├─ schemas/                 Playground 입출력 제안 스키마
└─ .github/                 GitHub Pages 배포 · PR 템플릿
```

`demo/`는 현재 공개 사이트가 아닙니다. 과거 실험의 재현과 출처 확인을 위해 남겨두었습니다. 연구 데이터는 경로·내용·해시를 유지합니다.

[폴더별 상세 안내](docs/REPOSITORY_GUIDE.md) · [문서 찾아보기](docs/README.md) · [브랜치 정리 기록](docs/maintenance/BRANCH_CLEANUP.md)

브랜치는 **main = 최종 발표 통합본**, **dev = 통합·Pages 배포 기준**입니다. 완료된 작업 브랜치는 정리하고, 아직 비교가 필요하거나 열린 PR에서 사용하는 브랜치는 보존합니다.

| 문서 | 내용 |
|---|---|
| [최종 발표·제출 자료](docs/presentation/README.md) | 발표 PDF·포스터·시연 영상·PPT 캡처·QR·편집 시안 |
| [설치·고객 연결](docs/final-release/CUSTOMER_QUICK_START.md) | 환경 설정, Library·Proxy, Evidence, 종료 |
| [아키텍처](docs/final-release/FINAL_ARCHITECTURE.md) | 구성 요소와 실제 보호 경계 |
| [실험 근거](docs/final-release/EXPERIMENT_EVIDENCE_MATRIX.md) | 수치별 출처, 조건, 분모와 제한 |
| [웹 UI](presentation-ui/README.md) | 프런트엔드 실행과 구조 |
| [팀 작업 규칙](docs/TEAM_WORKFLOW.md) | 개발·리뷰 흐름 |

## 팀

| 팀원 | 담당 |
|---|---|
| **오지송** | **PM · Platform / Integration / Release QA** |
| **이지원** | **Runtime / Enforcement** |
| **Fatin** | **Security Core** |
| **Wana** | **Evidence / Evaluation** |

<div align="center">

**GuardOn · 이화여자대학교 2026 졸업 프로젝트**

[공식 사이트](https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/) · [체험하기](https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#playground) · [영상·설명서](https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#resources)

</div>
