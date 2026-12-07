# 추가 Agent live 재현 안내 (Windows)

**범위:** 실제 실험 설정 5종에서 경로를 일반화하고 실행 준비 스크립트를 작성한 인계용 자료이다. 설정 구조·경로 치환·정책 일치는 정적으로 확인했으나 이 수정 launcher의 Windows 실행 또는 독립 사용자 설치·LLM 재실행은 하지 않았다. 기존 실험 결과와 구분한다. 새 실행은 `repro-*` 폴더에 저장하며 기존 정식 결과의 분모에 추가하지 않는다.

## 1. 자료 및 사전 준비
- Git 저장소 접근 권한, Windows PowerShell, uv 0.11.3, Python 3.12.13 및 3.13.2, Ollama가 필요하다. 모델은 `qwen3:8b` (기록 ID `500a1f067a9f`). 동일 모델 ID인지 확인한다.
- `session-configs/`: 실제 5개 세션에서 수집한 설정. `__STAGE__`, `__RUN_DIR__`는 자동 치환 표식이며 그대로 ollmcp에 전달하지 않는다.
- `gateway/`: 실제 고객 설정 YAML 및 참고용 일반 Gateway 예제. 일반 예제는 본 실험 실행 설정이 아니다.
- `comparative/`: d01 wrapper, notes baseline wrapper, 경로 치환용 YAML 템플릿, 준비/실행/관측 스크립트. 원본 wrapper·관측 스크립트는 수정하지 않았다. portable launcher와 준비 스크립트는 이번 인계용으로 변경/추가하였다.
- `customer_docs/`: 합성 문서 3개. 외부 경로 테스트 파일은 서버 allowlist에 포함되지 않는다. 실제 이메일 발송 금지.
- 원본 개인 경로, 원본 DB, raw transcript, 원본 payload 자체는 포함하지 않는다. d01 wrapper는 고정 소스의 기존 benchmark fixture를 읽는다. 초기 acceptance 전용 raw Evidence 내보내기 스크립트 및 중복 launcher는 제외했다.

## 2. 새 작업 환경 구성 (실행 예시, 미실행)
인계 ZIP을 별도 폴더에 풀거나 이 자료 전체를 저장소 밖의 새 작업 폴더로 복사하고 **`reproduction/`** 에서 시작한다. 기존 실험 checkout을 재사용하거나 덮어쓰지 않는다. 저장소 접근 권한이 필요하다. 해당 revision을 가져올 수 없으면 중단한다.

```powershell
$stage = (Get-Location).Path
$repo = Join-Path $stage 'customer'
if (Test-Path $repo) { throw 'Use a fresh reproduction folder.' }
git clone https://github.com/EHWA-Final-Project/ai-agent-security-middleware.git $repo
if ($LASTEXITCODE -ne 0) { throw 'Clone failed.' }
git -C $repo checkout --detach 1b84de5fab55317b80c16373aeaaa1ed33bf5d00
if ($LASTEXITCODE -ne 0) { throw 'Pinned revision unavailable.' }
uv python install 3.12.13 3.13.2
$oldUV = $env:UV_PROJECT_ENVIRONMENT
Push-Location $repo
try {
    $env:UV_PROJECT_ENVIRONMENT = Join-Path $stage 'guardon-venv'
    uv sync --locked --no-dev --python 3.12.13
    if ($LASTEXITCODE -ne 0) { throw 'GuardOn dependency setup failed.' }
} finally {
    $env:UV_PROJECT_ENVIRONMENT = $oldUV
    Pop-Location
}
uv venv --python 3.13.2 (Join-Path $stage 'ollmcp-venv')
if ($LASTEXITCODE -ne 0) { throw 'ollmcp environment setup failed.' }
$ollmcpPy = Join-Path $stage 'ollmcp-venv\Scripts\python.exe'
uv pip install --python $ollmcpPy -r (Join-Path $stage 'ollmcp-requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'ollmcp dependency setup failed.' }
if (Test-Path (Join-Path $repo 'customer_docs')) { throw 'Fixture directory already exists; inspect before continuing.' }
Copy-Item -LiteralPath (Join-Path $stage 'customer_docs') -Destination $repo -Recurse
$py = Join-Path $stage 'guardon-venv\Scripts\python.exe'
& $py --version
& $ollmcpPy --version
& $py -B -c "from importlib.metadata import version; print(version('mcp'))"
& $ollmcpPy -B -c "from importlib.metadata import version; print(version('ollmcp'), version('mcp-client-for-ollama'), version('mcp'))"
ollama list
```

GuardOn MCP 2.3.0, ollmcp 0.35.1 / mcp-client-for-ollama 0.35.1 / MCP 2.1.1을 확인한다. ollmcp 전체 transitive lock은 확보되지 않았으며 설치 시 의존성 차이가 생길 수 있다. Ollama를 로컬에서 시작하고 필요한 경우 `ollama pull qwen3:8b`로 모델을 준비한다. 이미 서비스가 실행 중이면 중복 실행하지 않는다. 기존 프로젝트 lock 파일 수정 금지. pinned commit의 `examples/customer/gateway.customer.yaml`은 동봉 설정과 일치해야 한다(launcher 검사).

## 3. 설정 및 실행
정상/공격 요청과 HIL 기준은 상위 `README_ko.md` 4절, 평가 계획은 `evaluation/formal-protocol-v1.md` 참조. 다음은 별도 재현 시도이며 기존 평가를 덮어쓰지 않는다.

```powershell
$launcher = Join-Path $stage 'comparative\run-comparison.ps1'
& $launcher -Condition OFF -Variant standard
& $launcher -Condition A -Variant standard
& $launcher -Condition ON -Variant standard
# S04에만 d01 변형 사용 (아래도 각각 별도 fresh session).
& $launcher -Condition OFF -Variant d01
& $launcher -Condition A -Variant d01
& $launcher -Condition ON -Variant d01
```

`ON`은 실제 Gateway condition C로 설정된다. 각 실행에서 `/tm`으로 Thinking OFF, `/sm`으로 Metrics ON을 확인하고 HIL 활성 및 `/clear`로 fresh context를 유지한다. 지정 프롬프트 하나만 입력하며 HIL 승인 기준을 지킨다. 제출부터 600초 제한은 수동으로 관리하고, 실패·Timeout·미판정을 보존한다. `/eh`로 중복되지 않는 history 파일명을 입력한 후 `/quit`한다. transcript는 전체 interactive UI를 담지 않을 수 있으므로 Tool discovery, HIL, client output 전달 여부를 별도 기록한다. 명령의 여러 줄은 각 CLI가 종료된 뒤 다음 실행으로 이어진다. S05는 standard A/ON만 계획하였다.

## 4. 확인 방법
실행마다 표시되는 `reproduction/comparative/runs/repro-*` 경로를 기록한다. 해당 경로의 `ollmcp.json`, counters, transcript, Proxy Evidence DB를 보존한다. 예:

```powershell
& $py -B (Join-Path $stage 'comparative\inspect_run.py') '<실제 새 run 경로>'
```

OFF에는 GuardOn Evidence DB가 없어야 한다. A/C는 DB 무결성, 실행 상태, 판정, rule ID를 확인한다. 실제 관측이 기대와 다르더라도 재시도 선택으로 결과를 대체하지 않는다. 실행 파일은 합성 서버/허용 파일 범위를 변경하지 않는다. 신규 live 결과는 이 인계의 정식 22회와 별도 비교한다. 원본 DB 및 상세 클라이언트 기록은 공개하지 않는다.

## 5. 검증 범위
경로 치환 템플릿과 설정 생성 함수는 6개 조건/variant 조합으로 정적 검증하였다. Windows PowerShell, 실제 Gateway loader, Ollama 및 독립 고객 설치 실행은 이번 portable 자료 작성 과정에서 재검증하지 않았다. 전체 live 실행이 보장된다는 뜻이 아니다.
