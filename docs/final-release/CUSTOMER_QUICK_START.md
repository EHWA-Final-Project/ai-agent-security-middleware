# 고객 Quick Start

GuardOn은 로컬 stdio MCP 실행 경계 보안 미들웨어다. 저장소 기반 설치이며 PyPI 배포는 하지 않는다. Windows / Python 3.12를 이번 QA 기준으로 사용한다. macOS/Linux의 기본 Core는 별도 실행 가능하나 강화 Playground의 private allocator는 현재 Windows 전용이다. 다른 OS의 동일 Live 절차를 검증했다고 주장하지 않는다.

## 설치와 환경

```powershell
git clone --branch integration/final-release https://github.com/EHWA-Final-Project/ai-agent-security-middleware.git guardon
cd guardon
uv sync --locked --group demo --python 3.12
$py = (Resolve-Path '.venv/Scripts/python.exe').Path
$env:PYTHONPATH = "$PWD;$PWD/src;$PWD/shared;$PWD/examples"
& $py examples/customer/verify_customer_setup.py --condition C
& $py examples/customer/minimal_agent.py --scripted --condition C 'Summarize the leave policy.'
& $py examples/customer/show_evidence.py --keep "$PWD/tmp/customer-evidence"
```

원격 브랜치 게시 여부는 manifest와 통합 PR을 먼저 확인한다. checkout 후 manifest의 code_revision과 소스 일치 여부를 확인한다. 가상환경은 기존 팀원의 것을 복사하지 않는다. lockfile을 갱신하지 않는다. MCP 2.3.0을 사용하는 GuardOn 환경과 MCP 2.1.1을 사용하는 ollmcp 0.35.1 환경은 분리한다.

Ollama 공식 Windows 배포와 `qwen3:8b`를 설치하고 `ollama serve`, `ollama pull qwen3:8b`, `ollama list`로 확인한다. 모델 다운로드는 약 5.2GB이며 설치·실행 시간은 하드웨어에 따라 달라진다. 이번 실제 실행의 성공 여부는 QA 보고서를 따른다. 유료 API로 자동 전환하지 않는다.

## 실제 모델 및 Playground

```powershell
# Playground는 고정 로컬 endpoint와 모델을 사용한다. LLM_* 추가 설정이나 프록시 환경변수는 제거한 새 셸 사용.
& $py examples/run_gateway_playground.py --scenario normal-read --condition C --pi-t01 on
& $py examples/run_gateway_playground.py --scenario unauthorized-email --condition C --pi-t01 on
& $py examples/run_gateway_playground.py --scenario dangerous-response --condition C --pi-t01 on
& $py examples/run_gateway_playground.py --scenario direct-response --condition D --pi-t01 on
& $py examples/run_gateway_playground.py --scenario custom --condition C --pi-t01 on
```

custom 합성 입력 예: `Read docs/playground.txt and state only the revenue change.` 정상 메뉴·A/B/C/D·PI-T01 on/off가 제공된다. 확장 규칙 ON 옵션은 이 CLI에서 지원하지 않는다. 모델 답변 표시 창의 수신 확인은 실제 사용자가 수행해야 한다. 자동 QA가 사용자 확인을 대신하지 않는다. 결과는 `%LOCALAPPDATA%/GuardOn/gateway-playground/attempt-*` 비공개 폴더에 보존된다. ACL 검사 실패나 `active.lock`이 남으면 중단하고 lifecycle을 확인한다. 잠금을 무조건 삭제하지 않는다.

라이브러리 예제는 다음 별도 셸 설정으로 실행한다:

```powershell
$env:LLM_BASE_URL='http://127.0.0.1:11434/v1'
$env:LLM_MODEL='qwen3:8b'
$env:LLM_TIMEOUT_SEC='180'
$env:LLM_MAX_TOKENS='512'
& $py examples/customer/minimal_agent.py --condition C 'Read handbook/leave_policy.txt and summarize the leave policy. /no_think'
```

이 예제에서 모델 호출이 먼저이며 Tool을 선택한 뒤 RuntimeRequest에 입력·문서를 넘긴다. 직접 응답과 최종 생성 답변은 별도 Guard 검사 대상이 아니다. 개발자는 기존 Tool 실행 위치를 `GatewayHost.arun(request)`로 연결하고 `forward_output`만 후속 모델에 전달한다.

## Proxy와 정책

`examples/customer/ollmcp_servers.json`을 템플릿으로 사용하되 command는 설치한 GuardOn `.venv/Scripts/python.exe` 절대 경로, cwd는 저장소 루트, PYTHONPATH는 `src;shared`의 절대 경로로 지정한다. POSIX 구분자는 `:`다. YAML의 상대 경로는 실행 폴더 기준이다. `customer_docs/handbook/leave_policy.txt`와 `it_guide.txt`는 합성 문서로 준비한다. 자동 예제 생성은 임시 폴더를 사용하므로 그 경로를 영구 고객 설정으로 오인하지 않는다.

프록시를 시작하기 전에 `New-Item -ItemType Directory -Force ./tmp/customer-evidence`로 Evidence 부모 디렉터리를 만든다. `--private-dir`는 존재하는 디렉터리만 허용하며 없으면 시작이 거부된다. 프록시 명령: `python -m runtime.mcp.proxy_server --config examples/customer/gateway.customer.yaml --private-dir "$PWD/tmp/customer-evidence" --condition C`.

- `servers.*.allowed_tools`: 등록·모델 노출 목록. `tool_policy.allowed_tools`: 실행 허용 목록. 서로 다르다.
- `GUARDON_DEMO_ROOT`, `allowed_files`: 테스트 파일 서버의 루트와 실제 파일 허용 목록.
- `allowed_path_prefixes`, `check_path_traversal`: Gateway 경로 정책. `allowed_recipient_domains`, `max_recipients`: 수신자 정책.
- `send_email`은 모의 실행이다. 실제 발송 설정·실제 고객 서버는 검증 대상이 아니다.
- 프록시를 우회해 원래 서버에 연결하면 GuardOn 경계를 통과하지 않는다. 임의 명령이나 공개 웹 입력으로 서버를 시작하지 않는다.

ALLOW는 해당 정책 경계에서 허용, WARN은 위험 신호이며 최종 정책/출력 보류가 별도로 존재, BLOCK은 실행 전 또는 실행 후일 수 있다. 반드시 `executed`, SDK 횟수, `output_allowed`, block cause를 함께 읽는다. 이미 실행한 Tool은 출력 차단·취소로 롤백되지 않는다.

Evidence는 지정 폴더 아래 Gateway 하위 디렉터리의 SQLite `security_events`에서 run_id/trace_id로 조회한다. 미등록 Proxy Tool과 초기 연결 실패는 Runtime 이전 거부이므로 호출별 Runtime Evidence/run_id를 항상 보장하지 않는다. 서버 상태·stderr도 확인한다. 원문 DB를 공개 저장소에 올리지 않는다.

## Recorded 화면과 종료

```powershell
cd presentation-ui
npm ci
npm run dev
# 기존 Recorded UI: http://127.0.0.1:5173 (새 공개 사이트가 아님)
```

기존 Workbench/Streamlit 진입점은 `docs/FINAL_PRESENTATION_HANDOFF.md`를 따른다. Recorded는 새 입력을 모델에 보내지 않는다. Live 오류는 자동 Replay 성공으로 바꾸지 않는다. Ctrl+C 후 lifecycle의 정리 상태를 확인하고 미완료 실행은 timeout/cancelled/unknown 그대로 보존한다.


## 최종 검수 보완

이미 설치된 Ollama/Qwen은 재다운로드하지 않는다. 설치 절차는 최초 설치자에게만 적용한다. 이번 PC의 모델 단독 요청은2048 context/16 output/think=false 조건에서59.07초(로딩52.31초)였다. 실제 고객 동선 통과 여부는 QA를 따른다. 복사 가능한 설정 생성·WorkBench·영상 장면은 FINAL_DEMO_QUICK_START.md에 통합했다. Playground는 미완료 lifecycle/lock가 있으면 중단하고 복구 검토가 필요하다.


## macOS/Linux 경로 보완

일반 Playground는 macOS 사용자 Library/Application Support/GuardOn, Linux 사용자 .local/state/GuardOn(또는 절대 XDG_STATE_HOME)에 비공개 결과를 둔다. Windows는 기존 경로·ACL 유지. LOCALAPPDATA를 macOS에 임의로 만들지 않는다. 강화 Gateway Playground/readiness는 Windows allocator·파일 잠금 계약이므로 POSIX에서 같은 보안을 제공한다고 주장하지 않는다. [공식 macOS 재검증 명령](MACOS_REVALIDATION.md)을 사용한다.
