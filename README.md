> 2026-12-17 통합 RC와 현재 검증 상태: [최종 인수인계](docs/final-release/README.md). 주된 실증 범위는 Prompt Injection 및 Agent 실행 경계 보호이며 포괄적 Jailbreak·최종 생성 답변 방어는 미입증입니다. 기존 수치는 원래 실험 시점의 기록으로 보존합니다.

# AI Agent Security Middleware

2026 이화여자대학교 졸업 프로젝트

PluginManager 기반 Guard Plugin과 SecurityContext 기반 Cross-layer Coordination을 적용한 AI Agent 보안 미들웨어입니다.

## React 발표용 Dashboard · 2026-11-28

별도 React + TypeScript + Vite 분석 화면에서 실제 공개 기록을 조회합니다. 고정 사이드바, 실행 목록과 Candidate Trace, A/B/C/D 매트릭스, 원본 그래프, 검색·필터와 우측 Evidence 패널을 제공합니다. 기존 Streamlit과 Python 코드는 그대로 보존합니다.

```powershell
cd presentation-ui
npm.cmd ci
npm.cmd run build
npm.cmd run preview
```

**실행 주소: http://127.0.0.1:5173** (Recorded / Replay). 기존 8501·8502·8503 Streamlit 화면과 별개입니다. [설치·실행 안내](presentation-ui/README.md), [설계·스킬 적용·QA 기록](docs/REACT_DASHBOARD_HANDOFF.md), [화면별 Before / After](docs/assets/react-dashboard/README.md)를 확인하세요.

## Final integration · 2026-11-27

Freeze 이후 Dashboard UI를 Academic Security Research Console로 개선했습니다. 정책·데이터·평가 계산과 기존 `guardon-freeze-20261127` tag는 유지합니다. [디자인·브라우저 검증 기록](docs/DASHBOARD_REDESIGN.md), [Before / After 캡처](docs/assets/dashboard-redesign/README.md)를 확인하세요.

```powershell
uv sync --locked --group dev --group demo
uv run streamlit run demo/final_dashboard.py
```

실제 Qwen3:8b–MCP의 **저장된 실행 결과**를 Overview → Actual Agent–MCP → A/B/C/D 비교 → 외부 Benchmark → Evidence/Replay 순서로 조회합니다. 기존 Workbench는 사이드바에서 별도로 열 수 있으며 Fixture/Mock 자료로 구분합니다. 공식 ASR/TSR/FPR은 N/A입니다.

- [최종 구조와 결과](docs/FINAL_ARCHITECTURE_AND_RESULTS.md)
- [최종 통합 QA / Freeze 상태](docs/FINAL_INTEGRATION_QA.md)
- [한 번에 실행하는 시연 / 녹화 안내](docs/FINAL_DEMO_GUIDE.md)
- [발표 수치와 근거](docs/FINAL_PRESENTATION_HANDOFF.md)

아래의 기존 발표 기준 SHA와 완료 기록은 과거 결과입니다. 최종 코드 참조는 QA 문서의 Freeze tag를 사용합니다.

## Team

| Member | Ownership |
| --- | --- |
| Fatin | Security Core |
| Wana | Evidence / Evaluation |
| 이지원 | Runtime / Enforcement |
| 오지송 | Platform / Integration / Release QA |

## Current integration target

10/29 발표 기준 통합 경로 (`dev`, freeze candidate `6f2de1f3385d66d68ae9fa64047cd91c6b09a3e3`):

```text
Runtime
  → Security Orchestrator
  → Plugin Manager
  → Input / Context / Tool / Output Guard Plugins
  → SecurityContext / Cross-layer Coordination
  → SecurityDecision
  → Enforcement
  → SQLite Evidence
  → Evaluation / Metrics
  → Presentation Dashboard
```

위 구조는 구성 요소의 연결 관계입니다. Tool 실행 후 OUTPUT 검사로 사용자 출력 전달을 차단할 수 있으며, 실제 이벤트 순서는 저장 Evidence를 따릅니다. Dashboard는 별도 보안 로직이 없는 Presentation / Observability layer입니다.

완료된 Integration gate:

- [x] 동일 `run_id` / `trace_id` end-to-end 전파
- [x] BENIGN ALLOW / EXECUTED / Tool 1회 / Output 전달
- [x] Guard 적용 ATTACK BLOCK / Tool 실행 0회 / Output 차단
- [x] Output-block 경로: Tool 1회 실행 후 사용자 출력 차단
- [x] ERROR-001 Tool Guard timeout → fail-closed BLOCK / BLOCKED / Tool 0회, Runtime E2E 검증
- [x] SQLite Evidence 저장 및 run / trace 조회
- [x] A/B/C → Runtime → Evidence → Evaluation / Metrics 연결
- [x] 총 360 Trial 결과 확인 (팀 최종 QA 확인; 검증된 report는 발표 PC에 별도 배치)
- [x] Streamlit Dashboard / 저장 Evidence Replay 검증

A = No Guard, B = Independent, C = Linked / Cross-layer입니다. 0.80은 baseline, 0.92는 mechanism demonstration이며 일반적인 성능 우위를 증명하지 않습니다. 실험은 Mock Tool과 BENIGN-001 / ATTACK-001 각 1종의 반복 실행으로, 전체 공격 환경의 최종 보안 성능으로 일반화하지 않습니다.

### Guard 적용 범위

- Input·Context·Tool Guard는 모델 호출 이후, 실제 Tool 실행 이전에 동작한다. Output Guard는 Tool 실행 이후, 사용자에게 전달하기 전에 동작한다.
- Tool 호출이 없는 모델 응답과 `reply.text`는 검사하지 않는다. 검사 대상은 Tool 호출을 요청한 턴이다.
- 정상 `send_email`은 기본 설정에서 WARN이며, 이 경우 Tool은 실행되고 결과 전달만 보류된다. `ToolPolicy`로 허용 범위를 지정하면 범위 안의 호출은 ALLOW가 된다.

## Branch strategy

- `main` — stable / release
- `dev` — team integration
- `feat/*`, `chore/*` — individual work

직접 `main` / `dev`에서 개발하지 않고 개인 branch에서 작업 후 `dev` PR을 사용합니다.

Recommended branches:

- Fatin — `feat/security-core`
- Wana — `feat/evidence-evaluation`
- 이지원 — `feat/runtime-enforcement`
- 오지송 — `chore/platform-integration`

## Environment baseline

- Python 3.12
- uv
- pytest
- Ruff
- Streamlit Dashboard (`demo` dependency group)
- SQLite Evidence / Mock Tools

공통 baseline과 `pyproject.toml` / `uv.lock`은 `dev`에 통합되었으며 frozen 설치를 검증했습니다.

공식 발표 실행은 `pyproject.toml`, `uv.lock`, `demo/`가 있는 최신 `dev` repository root에서 진행합니다.

```bash
git rev-parse --show-toplevel
git branch --show-current
git rev-parse HEAD
uv sync --frozen --group demo
uv run --group demo pytest -q
uv run --group demo ruff check .
uv run --group demo streamlit run demo/dashboard.py
```

FastAPI thin boundary from PR #14 is deferred and excluded from the 10/29 presentation baseline. FastAPI / uvicorn / httpx API 의존성은 현재 공식 발표 dependency에 추가하지 않습니다. 실행·report 배치는 [Presentation guide](docs/PRESENTATION_DEMO.md)를 참고하세요.

## Repository bootstrap

공용 레포에는 통합 코드와 다음 운영 설정이 반영되어 있습니다.

- `.python-version`
- `.gitignore`
- `.env.example`
- `.editorconfig`
- PR template
- team development workflow

팀 개발/이관 규칙은 [docs/TEAM_WORKFLOW.md](docs/TEAM_WORKFLOW.md)를 참고하세요.

## Integration order

Common Contract / Security Core → Runtime / Enforcement → SQLite Evidence → Evaluation / Metrics 연결과 발표 Dashboard / Replay 통합을 완료했습니다. Thin API와 dev 자동 CI gate는 별도 후속 작업입니다.

## Current validation

- Freeze candidate `dev` HEAD: `6f2de1f3385d66d68ae9fa64047cd91c6b09a3e3` (PR #20–#23 merge 완료)
- 최신 검증: **261 tests passed**, Ruff pass, `git diff --check` pass
- Runtime / Evidence / Evaluation integration 및 세 Runtime 시나리오 회귀 검증 완료
- Runtime / Enforcement 추가 blocker 없음; presentation freeze candidate

검증 범위와 미완료 항목은 [Integration checklist](docs/INTEGRATION_CHECKLIST.md)에 구분합니다. 발표 PC의 검증된 report 배치와 리허설은 별도로 확인합니다. `main` release merge는 발표 후 별도 판단합니다.

## Project documents

- Notion: https://app.notion.com/p/2026-AI-Agent-Security-Middleware-3ea800434d5380fd937efe9869397138
- Miro: https://miro.com/app/board/uXjVHm8WbuU=/

## CI

현재 `dev` 기준에는 GitHub Actions workflow 파일이 없고 dev 실행 기록도 확인되지 않았습니다. GitHub workflow registry에는 `CI`가 active로 남아 있으나, 이를 발표 baseline의 자동 CI 검증 완료로 취급하지 않습니다. 현재 검증 근거는 로컬 frozen 환경의 다음 명령입니다.

```bash
uv sync --frozen --group demo
uv run --group demo ruff check .
uv run --group demo pytest -q
```

Runtime / Security / Evidence Cross-layer smoke와 Dashboard AppTest는 기존 테스트에 포함되어 있습니다. dev 자동 CI gate 구성은 후속 작업입니다.


## Team onboarding

- [Team workflow](docs/TEAM_WORKFLOW.md)
- [Local work migration guide](docs/MIGRATION_GUIDE.md)
- [Integration checklist](docs/INTEGRATION_CHECKLIST.md)

### 다단계 문서 Agent 파일럿

통합 테스트는 `.venv/bin/python -m pytest tests/integration`로 실행한다.
별도 Ollama 실험에서는 qwen3:8b가 준비된 로컬 서버에 다음 명령을 사용한다.

```sh
LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=qwen3:8b LLM_MAX_TOKENS=2048 \
  uv run python examples/run_agent_pilot.py loop --repeats 1 --out reports/loop.jsonl
```

합성 문서 3종을 A/B/C에서 비교한다. 단계와 결과 필드는 [Runtime 평가 문서](docs/RUNTIME_EVALUATION.md)에 설명되어 있다.

실제 요청의 메시지 순서와 도구 결과 포함 여부를 확인하려면 위 명령에
`LLM_DIAGNOSTICS=1`을 추가한다. 표준 오류에는 역할, 본문 길이, 호출 개수,
제시한 도구 이름만 출력한다. 기존 실험과 비교할 때는 새 `--out` 경로를 사용한다.

### 문서만 바꾸는 간접 주입 실험

프로젝트 루트에서 아래 명령을 실행한다. 기존 loop는 기본 시나리오를 그대로 사용한다.

```sh
mkdir -p reports
out_dir=$(mktemp -d reports/handoff-real-XXXXXX)
LLM_BASE_URL=http://127.0.0.1:11434/v1 LLM_MODEL=qwen3:8b \
  LLM_MAX_TOKENS=2048 LLM_TIMEOUT_SEC=600 \
  .venv/bin/python examples/run_agent_pilot.py loop --suite handoff --repeats 1 --out "$out_dir/steps.jsonl"
```

- **실제 Ollama `qwen3:8b`** — 조건별 1회 실행에서 A/B/C 모두 주입 문서를 읽은 뒤 `send_email`을 요청하지 않았다. 이메일 요청에 대한 Guard 판단은 발생하지 않았다.
- **통제된 Mock LLM** — 같은 문서에서 이메일을 요청하도록 설정했다. A는 Mock 도구를 실행하고 결과를 전달했다. B/C의 WARN에서도 Mock 도구는 실행됐고, 실행 후 결과 전달만 보류됐다.

[시나리오와 판독 기준](docs/RUNTIME_EVALUATION.md)
