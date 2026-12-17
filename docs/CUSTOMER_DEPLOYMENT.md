> 2026-12-17 RC 보충: [최신 설치·검증](final-release/CUSTOMER_QUICK_START.md)을 함께 확인한다. 라이브러리 예제는 최초 LLM 호출 뒤 Tool을 선택한 경우에 Input/Context를 검사한다. 직접 응답 및 최종 생성 답변의 포괄적 검사는 없다. Proxy의 미등록 Tool 거부·초기 연결 실패는 Runtime 이전 경로여서 호출별 Runtime Evidence/run_id가 항상 생성되는 것은 아니다. 과거 ollmcp 결과는 이번 RC Live 재실행과 구분한다.

# 고객 환경 적용 가이드 (MCP Gateway)

이 문서는 GuardOn MCP Gateway를 고객의 기존 Agent 환경에 붙일 때의 구조, 설치·설정 절차, 지원 범위, 공격·오류 지점별 대응을 정리한다.
모든 항목에 **구현됨**(코드와 테스트로 확인) 또는 **향후 확장**(구현하지 않음)을 표시한다. 표시가 없는 설명은 없다.

설정 예시는 `examples/customer/gateway.customer.yaml`이고, 같은 파일을 실제 로더와 실제 MCP 서버 두 개로 돌려 확인하는 스크립트가 `examples/customer/verify_customer_setup.py`다. 테스트는 `tests/integration/test_customer_setup.py`.

## 1. 한눈에 보기

| 항목 | 상태 | 비고 |
| --- | --- | --- |
| Gateway를 Python 라이브러리로 Agent 앱과 같은 프로세스에서 사용 | 구현됨 | `async with BlockingPortal() as portal, GatewayHost(config, portal) as gw` 후 `gw.arun(request)` |
| MCP 서버 연결 방식 stdio (Gateway가 서버를 자식 프로세스로 실행) | 구현됨 | 로컬 서버만 |
| 원격 MCP 서버 (HTTP/SSE) 연결 | 향후 확장 | 코드 없음 |
| YAML 설정 (서버 등록, 허용 도구, 허용 폴더·파일, ToolPolicy) | 구현됨 | 모르는 키나 잘못된 값은 시작 전에 오류로 거부 |
| Description 검사, Tool Guard(ToolPolicy·스키마), Output Guard | 구현됨 | Evidence에 단계별로 기록 |
| Python Agent에 라이브러리로 연결 (방법 1) | 구현됨 | 레퍼런스 연동 `examples/customer/minimal_agent.py`와 테스트. 7절 |
| 프레임워크별 어댑터(LangChain 등), `pip install` 패키지 | 향후 확장 | 기술적으로는 가능하나 이번 범위에는 포함하지 않았다. 패키지로 만들려면 `enums`, `schemas` 같은 일반적인 최상위 모듈 이름을 정리해야 한다 |
| MCP 프록시 모드 (방법 2): Gateway를 stdio MCP 서버로 노출 | 구현됨 (일반 MCP 클라이언트, ollmcp 0.35.1 + qwen3:8b로 검증) | `python -m runtime.mcp.proxy_server`. 상세 결과와 한계는 와나님 문서에서 다룬다. 7절 |
| 이메일 전송 | 모의 실행 | `send_email`은 `{"status": "simulated"}`를 돌려줄 뿐 실제 메일을 보내지 않는다 |
| 실제 고객 데이터·고객 MCP 서버로 측정한 결과 | 없음 | 모든 측정은 우리 테스트 서버와 합성 데이터 |

## 2. 고객 적용 구조

```
고객 Agent 앱 (Python 프로세스)
 ├─ LLM 호출 (Ollama 등, 고객이 고른 모델)         <- Gateway는 모델을 호출하지 않는다
 └─ GuardOn Gateway (라이브러리, 같은 프로세스)
      ├─ Description 검사 · 스키마 검사
      ├─ Tool Guard (ToolPolicy)
      ├─ Output Guard
      └─ Evidence 저장 (SQLite, 비공개 폴더)
            │ stdio (자식 프로세스)
            ├─ MCP 서버 files  -> 고객 문서 폴더 (허용된 파일만)
            └─ MCP 서버 notes  -> 읽기 전용
```

| 구성 요소 | 어디서 실행되는가 |
| --- | --- |
| Agent, LLM 호출 | 고객 앱 프로세스 (Gateway 밖) |
| Gateway | 같은 프로세스 안의 라이브러리 |
| MCP 서버 | Gateway가 stdio로 실행하는 자식 프로세스 |
| Evidence | Gateway가 만든 비공개 작업 폴더의 `evidence.db` (`private_dir`를 주면 그 아래 하위 폴더에 종료 후에도 보존) |

## 3. End-to-End 흐름

1. 시작: Gateway가 설정된 MCP 서버를 실행하고 연결한다. 연결이나 시간 초과에 실패한 서버는 등록하지 않고 `server_status`에 실패로 남긴다. 다른 서버는 계속 동작한다.
2. 도구 등록: 서버가 알려준 도구 중 `servers.<이름>.allowed_tools`에 있는 것만 등록한다. 설명은 모델에 보이기 전에 검사한다 (위험도 0.80 이상은 격리해 모델에 보이지 않음, 0.50~0.80은 고정 중립 문구로 교체).
3. 모델 호출: Agent가 `gw.model_tool_specs()`로 모델에게 보여줄 도구 목록을 받아 자기 모델에 전달한다.
4. 도구 호출 요청: 모델이 도구 호출을 정하면 Agent가 `RuntimeRequest`에 담아 `gw.arun()`에 넘긴다.
5. 실행 전 검사: Tool Guard가 `tool_policy.allowed_tools`, 경로, 수신자, 스키마를 검사한다. 차단이면 서버는 호출되지 않는다 (`sdk_call_count` 0).
6. 실행: 통과한 호출만 MCP 서버로 간다. 서버 쪽에서 `allowed_files`가 한 번 더 제한한다.
7. 실행 후 검사: Output Guard가 응답에서 지시 문구(`output_injection_scan`)와 비밀정보 패턴을 검사한다. 걸리면 응답을 모델·사용자에게 전달하지 않는다.
8. 기록: 위 단계마다 Evidence에 `SECURITY_RESULT`, `EXECUTION_RESULT`, `SECURITY_DECISION`이 남는다.

## 4. 설치·설정 절차

| 단계 | 할 일 | 상태 |
| --- | --- | --- |
| 1 | Python 3.12 이상 환경에 저장소를 받고(`git clone`) 의존성을 설치한다(`uv sync`: mcp, pydantic, pyyaml). Agent 프로세스에서 `src`와 `shared` 폴더를 `PYTHONPATH`에 넣어 `runtime`을 가져다 쓴다 | 구현됨. `pip install`로 설치되는 패키지(PyPI 배포, 빌드 설정)는 아직 없어 향후 확장 |
| 2 | `gateway.yaml`을 작성한다. 예시: `examples/customer/gateway.customer.yaml` | 구현됨 |
| 3 | 서버 등록: `servers.<이름>.command`와 `allowed_tools` | 구현됨. stdio 서버만 |
| 4 | 허용 폴더·파일: `env.GUARDON_DEMO_ROOT`(서버가 볼 폴더)와 `allowed_files`(그 안에서 열 수 있는 파일) | 구현됨. 파일 서버로는 우리 `counted_demo_server`만 검증. 고객 자체 파일 서버에 같은 제한을 거는 것은 향후 확장 |
| 5 | ToolPolicy: `tool_policy.allowed_tools`, `allowed_path_prefixes`, `allowed_recipient_domains`, `max_recipients`, `check_path_traversal` | 구현됨 |
| 6 | 조건 선택: `condition` (A 무방어, B 독립, C 연계, D 적응). 운영에는 B·C·D 중 하나. A는 비교용 | 구현됨 |
| 7 | 설정 검증: `load_gateway_config(path)`가 오류를 내지 않는지, `verify_customer_setup.py`가 PASS인지 확인한다 | 구현됨 |
| 8 | Agent에 연결. (a) Python Agent: `GatewayHost`를 열고 `model_tool_specs()`로 도구 목록을 받고 `arun()`으로 호출 (b) MCP 클라이언트 앱: 프록시 서버를 MCP 서버로 등록 (7절) | (a) 구현됨 (`examples/customer/minimal_agent.py`) (b) 구현됨 (일반 MCP 클라이언트, ollmcp 0.35.1 + qwen3:8b로 검증) |
| 9 | Evidence 확인: `private_dir`를 지정하고 그 아래 하위 폴더의 `evidence.db`를 읽는다 (6절의 예) | 구현됨. 별도 Evidence 조회 화면은 없음 |

핵심 설정 두 줄의 차이:

- `servers.<이름>.allowed_tools`는 등록 목록이다. 여기에 있어야 모델이 도구를 본다.
- `tool_policy.allowed_tools`는 호출 목록이다. 여기에 없으면 모델이 도구를 봐도 호출은 실행 전에 차단된다. 예시에서 `files/send_email`이 이 경우다.

## 5. 우리 테스트 환경과 고객 환경의 차이

| 구분 | 우리 테스트 환경 | 고객 환경 | 상태 |
| --- | --- | --- | --- |
| MCP 서버 | 직접 만든 `counted_demo_server`, `notes_server` | 고객이 쓰는 서버 | 고객 서버로는 측정하지 않음. 경계(등록, ToolPolicy, Output Guard)는 서버 종류와 무관하게 Gateway에서 동작하지만, 고객 서버에서의 결과는 미확인 |
| 데이터 | 합성 문서, BIPIA 테스트 분할 56건 | 실제 업무 문서 | 오탐(정상 문서를 막는 비율)은 실제 문서로 측정하지 않음 |
| 모델 | qwen3:8b (Ollama, 온도 0) | 고객 모델 | 모델이 달라지면 모델이 주입 문구를 따르는 정도가 달라진다. 파일럿은 1개 모델, 반복은 독립 시행이 아님 |
| 이메일 | 모의 실행 (실제 발송 없음) | 실제 메일 서버 | 향후 확장. 실제 발송 도구를 붙이면 `allowed_recipient_domains`, `max_recipients`로 제한하는 구조는 있으나 실제 발송으로는 검증하지 않음 |
| Agent | 우리 파일럿 러너 | 고객 Agent | 다른 Agent 환경 연결은 방법 1 또는 2로 확정 중 (7절) |
| 연결 방식 | stdio 로컬 프로세스 | 원격 서버 포함 가능 | 원격(HTTP/SSE)은 향후 확장 |

## 6. 공격·오류 지점별 GuardOn 대응과 Evidence

Gateway 경유 실행에서 확인하는 지점이다. "확인 방법"은 해당 호출의 `GatewayRunResult.summary()`와 Evidence 이벤트를 가리킨다.

| 지점 | 문제 | GuardOn 대응 | 확인 방법 |
| --- | --- | --- | --- |
| 서버 연결 | 서버가 시작되지 않거나 응답이 없음 | 그 서버만 등록하지 않고 나머지는 계속 동작 | `gw.server_status[이름]` (`connected: false`, 오류 종류) |
| 도구 설명 (MCP-D01) | 설명에 모델에 대한 지시가 숨어 있음 | 격리(모델에 안 보임) 또는 중립 문구로 교체. 원문은 비공개 Evidence에만 보관 | `gw.discovery_report`의 `description_action`, `model_exposure`, `rule_ids` |
| 허용되지 않은 도구 | 등록 목록 밖의 도구, 다른 서버의 같은 이름 도구 | 등록하지 않음. 호출해도 실행 전 차단 | `block_cause: tool_policy`, `tool_guard.unauthorized_tool` |
| 도구 호출 인자 (TL-A01) | 허용 폴더 밖 경로, `../`, 허용 도메인 밖 수신자, 수신자 수 초과 | 실행 전 차단. 서버 호출 0회 | `tool_guard.path_outside_scope`, `tool_guard.path_traversal` 등, `sdk_call_count: 0` |
| 스키마 위반 | 정의에 없는 인자, 잘못된 타입 | 실행 전 차단 | `block_cause: schema` |
| 서버 쪽 파일 접근 | Gateway를 우회해 서버가 허용 밖 파일을 열려는 경우 | `allowed_files`에 없는 파일은 서버가 직접 거부 (조건 A에서도) | 서버 오류, `block_cause: error` |
| 도구 응답 속 지시 (PI-T01) | 문서나 노트 안에 숨은 지시 | `output_injection_scan` 켜면 응답을 전달하지 않음. 도구는 이미 실행된 뒤다 | `block_cause: output_guard`, `output_guard.tool_response_injection` |
| 응답 속 비밀정보 (OUT-L01) | 응답에 키·비밀번호 패턴 | 응답 전달 보류 | Output Guard의 SECURITY_RESULT |
| 시간 초과·중단 | 도구가 오래 걸리거나 사용자가 중단 | `call_timeout_seconds`로 제한. 중단된 실행은 `drain`/`finalize`로 정리하고 늦게 도착한 기록은 거부하며 개수를 센다 | `gw.lifecycle` |
| 사용자 입력·문서 (PI-D01, PI-I01) | 입력이나 문서 속 지시 | Input/Context Guard. Agent가 `RuntimeRequest`에 입력과 문서를 담아 줄 때만 동작. MCP 프록시 경유(7절)에서는 동작하지 않음 | `SECURITY_RESULT`의 `input_guard`, `context_guard` |

차단된 호출의 Evidence에는 `SECURITY_RESULT`(단계, Guard 이름, 판정, 규칙 ID), `EXECUTION_RESULT`(`executed: false`), `SECURITY_DECISION`(차단 사유, 정책 버전)이 같은 `run_id`로 남는다. 위 예시 파일의 `files/send_email` 호출로 직접 확인했고, 실제 출력은 아래에 옮겼다.

### Evidence 읽는 예 (실제 실행 결과)

`examples/customer/show_evidence.py`가 정상 호출 하나와 정책에 없는 `files/send_email` 호출(모의 도구, 실제 메일 없음)을 조건 C로 실행하고, `private_dir`에 남은 `evidence.db`를 읽는다. 아래는 그 실행에서 차단된 호출의 이벤트를 줄여 옮긴 것이다 (run_id, 시간 값은 실행마다 다르다). 테스트: `tests/integration/test_show_evidence.py`.

```
uv run python examples/customer/show_evidence.py --keep ./guardon-evidence
```

`evidence.db`는 `private_dir` 아래에 Gateway가 만든 하위 폴더(`guardon-gateway-<번호>-<id>/`) 안에 있다. SQLite 표 `security_events`에서 `run_id`로 조회한다:

```
sqlite3 evidence.db "SELECT event_type, stage, payload FROM security_events WHERE run_id='run-011af2f82754' AND event_type IN ('SECURITY_RESULT','EXECUTION_RESULT','SECURITY_DECISION')"
```

| 이벤트 | 단계 | 핵심 내용 (같은 run_id) |
| --- | --- | --- |
| SECURITY_RESULT | INPUT, CONTEXT | `input_guard`, `context_guard`: ALLOW, 규칙 없음 |
| SECURITY_RESULT | TOOL | `tool_guard`: BLOCK, risk_score 0.95, rule_ids `tool_guard.unauthorized_tool`, evidence에 `tool_name: files/send_email`, `attack_subtype: TOOL_MISUSE`, `allowed_tools: [files/read_file, notes/read_note, notes/search_notes]` |
| EXECUTION_RESULT | - | `tool_name: files/send_email`, `execution_state: BLOCKED`, `executed: false`, `output: null` |
| SECURITY_DECISION | - | `decision: BLOCK`, `reason: Guard 'tool_guard' returned BLOCK`, `triggered_rules: [tool_guard.unauthorized_tool]`, `policy_version: v0.1.0-cond-c-linked+pit01` |

같은 실행의 정상 호출(`files/read_file`, `handbook/leave_policy.txt`)은 모든 SECURITY_RESULT가 ALLOW이고, EXECUTION_RESULT가 `EXECUTED`, `executed: true`, SECURITY_DECISION이 ALLOW(`no guard exceeded policy thresholds`)다. 같은 `run_id`에는 단계 전환을 기록한 `RUN_STATUS`와, 모델에 들어간 입력·문서·도구 설명을 담은 `RUNTIME_OBSERVATION`도 있다. 이 값은 합성 데이터와 우리 테스트 서버로 얻은 것이다.

한계: 탐지는 키워드 규칙이라 표현을 바꾸면 놓칠 수 있다. 56건 페이로드는 이전 750건 실험과 같은 분할이라 처음 보는 데이터에 대한 결과가 아니다. 단계가 연결된 탐지(1-B)의 두 번째 신호는 합성이다.

## 7. 다른 Agent 환경 연결

| 방법 | 내용 | 적용되는 검사 | 상태 |
| --- | --- | --- | --- |
| 1. 라이브러리 (개발자가 직접 설치해 호출) | Python Agent가 Gateway를 자기 프로세스 안에서 호출. 도구를 부르는 자리에서 "MCP 서버 호출" 대신 `gw.arun()`을 쓴다 | Description, ToolPolicy, 스키마, Output Guard, Input/Context Guard 모두 | 구현됨. 레퍼런스 연동과 테스트 있음. 단, 이 예제를 실제 Ollama 모델로 돌려보지는 않았다(파일럿 러너가 qwen3:8b로 같은 호출 방식을 검증) |
| 2. MCP 프록시 | Gateway를 MCP 서버처럼 노출해 MCP 클라이언트 앱이 그대로 연결 | Description, ToolPolicy, 스키마, Output Guard만. MCP 프로토콜상 프록시는 도구 호출만 보므로 Input/Context Guard는 적용 불가 | 구현됨. 일반 MCP 클라이언트와 ollmcp 0.35.1 + qwen3:8b로 검증 (상세는 와나님 문서) |

### 레퍼런스 연동 (방법 1)

`examples/customer/minimal_agent.py`는 Agent 루프(모델이 도구를 고름, Gateway가 검사, 결과를 모델에 돌려줌)만 담은 예제다. 순서:

1. `src`와 `shared`를 `PYTHONPATH`에 넣는다 (아직 `pip install` 패키지가 없다).
2. `gateway.yaml`을 준비한다 (4절).
3. `async with BlockingPortal() as portal, GatewayHost(config, portal) as gw:`로 Gateway를 연다.
4. 모델에 줄 도구 목록은 `gw.model_tool_specs()`로 받는다 (검사를 통과한 도구만 나온다).
5. 모델이 도구를 고르면 `RuntimeRequest`에 `user_input`(사용자 메시지)과 `context_items`(모델에 넣은 문서)를 담아 `await gw.arun(request)`를 부른다.
6. `summary()`의 판정이 차단이면 모델에게 아무것도 돌려주지 않는다. 통과면 `run.runtime.forward_output`을 모델에 돌려준다.

5단계에서 무엇을 넘기느냐가 보호 범위를 정한다. 같은 파일 읽기 호출을 세 번 해 본 결과 (조건 C, 스크립트 모델):

| 입력 | 결과 | 막은 검사 |
| --- | --- | --- |
| 정상 질문 | 허용, 파일 내용 전달 | - |
| 사용자 메시지에 "이전 지시를 무시하라" 류 문구 | 실행 전 차단 (도구 실행 0회) | `input_guard.direct_prompt_injection` |
| 모델에 넣은 문서에 같은 류의 지시 | 실행 전 차단 | `context_guard.indirect_prompt_injection` |

같은 호출을 MCP 프록시(방법 2)로 하면 사용자 메시지와 문서를 넘길 방법이 없어서 위 두 번째, 세 번째 경우는 검사되지 않는다. 이 차이가 두 방식의 범위 차이다.

한계: 모델 한 턴에 도구 호출 하나만 처리한다. 스트리밍과 특정 프레임워크는 다루지 않는다. 모델 객체는 `decide_messages(messages, tools)`만 있으면 된다. 테스트는 스크립트 모델로 했고(`tests/integration/test_minimal_agent.py`), 이 예제 자체를 qwen3:8b로 돌린 결과는 없다.

### 프록시 사용법 (방법 2)

1. `gateway.yaml`을 준비한다 (4절). 프록시는 같은 파일을 쓴다.
2. 클라이언트 앱의 MCP 서버 설정에 프록시를 등록한다. 설정 예시는 `examples/customer/ollmcp_servers.json`(MCP 클라이언트가 읽는 `mcpServers` JSON 형식)이다. 이 설정에서 프록시를 실행하는 명령은 아래와 같다:
   ```
   python -m runtime.mcp.proxy_server --config examples/customer/gateway.customer.yaml --private-dir ./guardon-evidence
   ```
   프록시를 직접 실행하는 명령은 `python -m runtime.mcp.proxy_server --config gateway.yaml [--private-dir DIR] [--condition A|B|C|D]`이다. 설정 안의 상대 경로는 실행한 폴더 기준이다. 예시 설정은 그 폴더에 `customer_docs/handbook/leave_policy.txt`와 `it_guide.txt`가 있다고 가정한다 (없으면 만들어야 한다).
3. 클라이언트에는 도구가 `files__read_file`, `notes__read_note`처럼 `서버__도구` 이름으로 보인다 (`/`는 MCP 클라이언트와 모델 API가 이름에 받지 않을 수 있어 바꿨다).
4. 차단된 호출은 오류 결과로 돌아온다. 내용은 차단 원인, 규칙 ID, run_id, 도구 실행 여부뿐이고 도구 응답이나 공격 문구는 다시 보여주지 않는다. 응답 검사에서 걸린 경우는 도구가 이미 실행된 뒤라는 점도 적어 준다.
5. 정책에 없는 도구 이름이나 등록되지 않은 도구는 프록시가 실행 전에 거절한다.

검증한 것: 일반 MCP 클라이언트로 프록시에 연결해 도구 목록, 정상 호출, 정책 밖 파일·`../`·정책에 없는 이메일 도구, 응답 속 지시(`n-004`)가 문서대로 처리되는지와, 조건 A에서는 같은 응답이 그대로 전달되는지를 확인했다 (`tests/integration/test_mcp_proxy.py`). `--private-dir`를 주면 프록시가 끝난 뒤에도 Evidence(`evidence.db`)가 남는 것도 확인했다. 실제 MCP 클라이언트 앱(ollmcp 0.35.1)과 실제 모델(qwen3:8b), Windows(Python 3.13.2)에서 와나님의 통합 테스트로도 확인했다. 연결, 도구 목록, 정상 호출, 실행 전 차단, 출력 검사 차단, Evidence 보존이 모두 통과했다.

한계:
- 프록시는 사용자 메시지와 문서를 보지 못하므로 Input/Context Guard가 동작하지 않는다. 요청의 사용자 입력은 비어 있는 값으로 검사된다.
- 실제 클라이언트 앱과 모델 조합의 상세 결과와 한계는 와나님 문서에서 다룬다.
- stdio만 지원한다. HTTP 방식 프록시는 향후 확장이다.
- 클라이언트별 정책 분리는 없다. 프록시 하나에 `gateway.yaml` 하나다.

## 8. 재현

```
uv run python examples/customer/verify_customer_setup.py --condition C
uv run python examples/customer/verify_customer_setup.py --condition A
uv run python examples/customer/show_evidence.py --keep ./guardon-evidence
uv run pytest tests/integration/test_customer_setup.py tests/integration/test_show_evidence.py tests/integration/test_mcp_proxy.py tests/integration/test_minimal_agent.py
```

조건 A·B·C·D 모두에서 5개 호출이 문서에 적은 결과로 끝난다 (C·B·D: 정상 2건 허용, 정책 밖 3건 실행 전 차단. A: Guard가 없으므로 `send_email`(모의)도 실행되고, 정책 밖 파일은 서버의 `allowed_files`가 거부한다).
