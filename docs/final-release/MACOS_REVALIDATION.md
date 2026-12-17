# 지원 님의 macOS 최소 재검증

> 최종 종료 지시: 이 문서의 추가 실행·재검증 명령은 향후 재개용이다. 이번 개발/QA에서는 반복하지 않는다. Presentation Freeze는 한계를 공개하는 조건의 승인 후보이며 Strict Final Release NO-GO와 구분한다. 최신 판단은 FINAL_RELEASE_DECISION.md를 따른다.

기존 QA branch를 병합하지 않는다. 별도 디렉터리에 공식 branch를 clone하고 검증 SHA를 기록한다. 이번 수정 실행코드 기준은 `cc1e60f6ccdcdd5e4c5155ffe634a1aac8230a5c`이며 최신 문서 commit은 manifest와 PR57에서 확인한다. 과거 macOS 결과를 이 코드의 PASS로 옮기지 않는다.

```bash
git clone --branch integration/final-release https://github.com/EHWA-Final-Project/ai-agent-security-middleware.git guardon-official-qa
cd guardon-official-qa
git rev-parse HEAD
uv sync --locked --group dev --group demo --python 3.12
export PYTHONPATH="$PWD:$PWD/src:$PWD/shared:$PWD/examples"
QA_DIR=$(mktemp -d "$HOME/guardon-macos-qa.XXXXXX")
# 위에서 생성한 실제 경로를 사용한다. 기존 Evidence 폴더와 섞지 않는다.
```

새 터미널에서 기존 모델 override를 제거한다. 값을 출력하거나 API key를 로그에 남기지 않는다. 추가 LLM_*가 있다면 이름만 확인해 해제한다. Windows LOCALAPPDATA는 설정하지 않는다.

```bash
unset LLM_BASE_URL LLM_MODEL LLM_API_KEY LLM_TIMEOUT_SEC LLM_MAX_TOKENS LLM_MAX_TOKENS_PARAM LLM_DIAGNOSTICS
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
uv run python -m pytest -q -ra \
  tests/unit/test_pinned_text_contract.py \
  tests/unit/test_private_paths.py \
  tests/unit/test_enhancement_execution.py \
  tests/unit/test_gateway_readiness.py \
  tests/unit/test_gateway_evaluation_contracts.py \
  tests/integration/test_guardon_recorded_presentation.py \
  --junitxml="$QA_DIR/focused.xml"
uv run python -m pytest -q -ra tests/integration/test_gateway_runtime.py \
  -k 'cancelling or leaving_the_host' --junitxml="$QA_DIR/cancel.xml"
uv run python examples/run_guardon_playground.py --mode recorded --scenario normal-read --condition C
uv run python examples/customer/verify_customer_setup.py --condition C
uv run python examples/customer/minimal_agent.py --scripted --condition C 'Summarize the leave policy.'
uv run python examples/customer/show_evidence.py
```

XML은 필요시 위 새 비공개 폴더로 옮겨 보존한다. 원본 Evidence는 `show_evidence.py --keep <새-비공개-폴더>`로 유지할 수 있다. 집중검증 후 전체 `uv run python -m pytest -q -ra --junitxml=<새-비공개-폴더>/pytest.xml`을 한 번 실행하고 결과·SHA를 함께 전달한다. OS별 skip 사유를 기록하고 Windows 결과와 합산하지 않는다. 강화 Windows-only 프로필의 GUARDON_SCRIPTED_TEST_ROOT를 macOS에서 임의로 설정해 검사를 우회하지 않는다.

## 실제 모델 — 한 번씩, 실패하면 traceback 확보

모델은 기존 설치를 사용한다. `ollama list`와 `ollama ps`로 qwen3:8b 및 로딩 상태를 확인한다. 먼저 일반 Playground(강화 Gateway CLI와 다른 진입점)를 한 번 실행한다.

```bash
uv run python examples/run_guardon_playground.py --mode live --scenario direct-response --condition C
```

실패 시 터미널 요약과 사용자 Library/Application Support/GuardOn/playground/attempt-*/runtime.log의 traceback을 비공개로 전달한다. LOCALAPPDATA 오류라고 미리 단정하지 않는다. 성공하면 normal-read/unauthorized-email/dangerous-response/custom을 차례로 확인하되 timeout이면 반복을 중단한다. 모델 응답 창 수신 확인은 사람이 직접 수행한다. 일반 Playground 성공은 강화 Gateway Playground 성공을 뜻하지 않는다.

Library는 별도 셸에서 아래 설정으로 정상 요청 한 번을 확인한다. Scripted와 구분하고 timeout·모델 선택·Guard 판단·실행·전달을 각각 기록한다.

```bash
export LLM_BASE_URL=http://127.0.0.1:11434/v1
export LLM_MODEL=qwen3:8b
export LLM_TIMEOUT_SEC=240
export LLM_MAX_TOKENS=512
uv run python examples/customer/minimal_agent.py --condition C 'Read handbook/leave_policy.txt and summarize the leave policy. /no_think'
```

ollmcp Host는 지원의 이전 QA에서 미수행이다. 실제 Host 설치·모델 비교를 검증하지 않은 상태에서 Proxy integration8/8을 Host 수용 완료로 표시하지 않는다. 전체 재실험 대신 고객 가이드의 기존 Host 연결과 정상·비인가·위험출력 요청만 확인한다. 실패 기록·원문 Evidence를 공개 Git에 올리지 않는다.
