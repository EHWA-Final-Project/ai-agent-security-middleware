import { freeze, repository } from "./records";

export const guideSections = [
  {
    id: "requirements",
    title: "01 · 설치 전 요구사항",
    status: "범위 확인",
    text: "Git, Python 3.12, uv가 필요합니다. 저장소 기반 설치이며 PyPI 패키지가 아닙니다. Windows 고객 예제와 명시적 로컬 Host 요청을 검증했습니다. 수정본의 macOS native 전체 검증·Live 핵심 동선은 미완료입니다. Recorded 웹 체험에는 설치가 필요 없습니다.",
  },
  {
    id: "source",
    title: "02 · 소스 다운로드 · Python / uv",
    status: "고정 버전",
    text: "Presentation Freeze의 코드로 설치합니다. 저장소 루트의 새 PowerShell에서 실행하세요. 기존 가상환경은 복사하지 않으며 lockfile을 갱신하지 않습니다.",
    code: `git clone ${repository}.git guardon
cd guardon
git checkout ${freeze}
uv sync --locked --group demo --python 3.12
$py = (Resolve-Path '.venv/Scripts/python.exe').Path
$env:PYTHONPATH = "$PWD;$PWD/src;$PWD/shared;$PWD/examples"`,
  },
  {
    id: "setup",
    title: "03 · 환경 확인 · Scripted Library",
    status: "검증됨 · 합성 요청",
    text: "실제 모델 선택이 아닌 명시적 합성 요청으로 설치와 정책 연결을 확인합니다. 정상 파일·노트, 범위 밖 경로, traversal, 모의 이메일을 검증하는 예제입니다.",
    code: `& $py examples/customer/verify_customer_setup.py --condition C
& $py examples/customer/minimal_agent.py --scripted --condition C 'Summarize the leave policy.'`,
  },
  {
    id: "model",
    title: "04 · Ollama · Qwen3:8b",
    status: "Live 미완료",
    text: "로컬 모델을 사용할 때만 필요합니다. Ollama 공식 배포를 별도로 설치합니다. 모델은 약 5.2GB이며 이미 있으면 다시 다운로드하지 마세요. 현재 하드웨어의 최신 Library 요청은 120초 timeout이었습니다. 아래 안내는 Live 성공 보장이 아닙니다.",
    code: `ollama list
# 최초 설치에서 모델이 없을 때만: ollama pull qwen3:8b
# Ollama 서비스가 실행 중이 아닐 때만: ollama serve
$env:LLM_BASE_URL='http://127.0.0.1:11434/v1'
$env:LLM_MODEL='qwen3:8b'
$env:LLM_TIMEOUT_SEC='180'
$env:LLM_MAX_TOKENS='512'
& $py examples/customer/minimal_agent.py --condition C 'Read handbook/leave_policy.txt and summarize the leave policy. /no_think'`,
  },
  {
    id: "library",
    title: "05 · Python Library 연결",
    status: "실행 경계",
    text: "기존 Agent의 Tool 실행 위치를 GatewayHost.arun(request)로 연결하고 forward_output만 후속 모델에 전달합니다. examples/customer/minimal_agent.py가 실행 가능한 참조입니다. 모델 최초 호출 이후 Tool 후보가 생길 때 입력·문서를 검사합니다. 직접 답변과 최종 생성 답변을 모두 검사하는 구조가 아닙니다.",
    code: `# 저장소 루트에서, 합성 고객 파일을 준비한 뒤 사용
from pathlib import Path
import anyio
from anyio.from_thread import BlockingPortal
from runtime.dto import RuntimeRequest, ToolRequest
from runtime.mcp.gateway import GatewayHost
from runtime.mcp.gateway_config import load_gateway_config

async def main():
    config = load_gateway_config(Path("examples/customer/gateway.customer.yaml"))
    async with BlockingPortal() as portal, GatewayHost(config, portal) as gateway:
        gateway.model_tool_specs(turn=1)
        request = RuntimeRequest(
            user_input="Summarize the leave policy.", context_items=[],
            session_id="customer-demo", scenario_id="normal-read",
            tool_request=ToolRequest(tool_name="files/read_file",
                                    tool_arguments={"path": "handbook/leave_policy.txt"}))
        result = await gateway.arun(request)
        # 후속 모델에는 허용된 forward_output만 전달. 참조: minimal_agent.py
        print(result.summary())

anyio.run(main)`,
  },
  {
    id: "policy",
    title: "06 · 허용 폴더 · ToolPolicy",
    status: "고객 설정 필요",
    text: "examples/customer/gateway.customer.yaml을 확인하세요. GUARDON_DEMO_ROOT는 ./customer_docs, allowed_files는 handbook/leave_policy.txt와 handbook/it_guide.txt입니다. 해당 경로에 합성 문서를 먼저 준비하세요. servers.allowed_tools는 노출 목록, tool_policy.allowed_tools는 실행 허용 목록입니다. send_email은 노출되지만 실행 허용 목록에서 제외된 모의 Tool입니다. allowed_path_prefixes와 check_path_traversal도 유지합니다.",
    code: `# 최소 files 서버 설정 예시. customer_docs/handbook의 합성 파일을 먼저 준비하세요.
servers:
  files:
    command: ["{python}", "-m", "runtime.mcp.counted_demo_server"]
    allowed_tools: [read_file, send_email]
    env: {GUARDON_DEMO_ROOT: "./customer_docs"}
    cwd: "."
    output_text_keys: {read_file: content}
    allowed_files: [handbook/leave_policy.txt, handbook/it_guide.txt]
tool_policy:
  allowed_tools: [files/read_file]
  allowed_path_prefixes: [handbook]
  allowed_recipient_domains: [company.example]
  max_recipients: 2
  check_path_traversal: true
condition: C
output_injection_scan: true`,
  },
  {
    id: "proxy",
    title: "07 · MCP Proxy 연결",
    status: "로컬 stdio",
    text: "MCP Client → GuardOn Proxy → 실제 로컬 MCP 서버로 연결합니다. 이 사이트가 원격 MCP 서비스를 제공하는 것은 아닙니다. CLI는 stdio 입력을 기다리므로 일반 웹 서버처럼 접속하지 않습니다. 아래 명령과 같은 프로세스를 Host가 시작하도록 설정하세요. private-dir의 부모가 존재해야 합니다.",
    code: `New-Item -ItemType Directory -Force "$PWD/tmp/customer-evidence"
& $py -m runtime.mcp.proxy_server --config examples/customer/gateway.customer.yaml --private-dir "$PWD/tmp/customer-evidence" --condition C`,
  },
  {
    id: "host",
    title: "08 · MCP Host 설정",
    status: "명시적 요청 검증",
    text: "examples/customer/ollmcp_servers.json을 Host 설정 템플릿으로 사용하세요. command는 GuardOn .venv/Scripts/python.exe 절대 경로, cwd는 저장소 루트, PYTHONPATH는 src와 shared의 절대 경로로 바꿉니다. Windows 구분자는 세미콜론, POSIX는 콜론입니다. ollmcp 0.35.1 환경(MCP 2.1.1)과 GuardOn 환경(MCP 2.3.0)은 분리합니다. 기존 명시적 Host 요청 검증은 Live 모델 전체 동선의 성공 증거가 아닙니다. 원래 MCP 서버로 직접 연결하면 GuardOn을 우회합니다.",
    code: `{
  "mcpServers": {
    "guardon-gateway": {
      "command": "C:/guardon/.venv/Scripts/python.exe",
      "args": ["-m", "runtime.mcp.proxy_server", "--config", "C:/guardon/examples/customer/gateway.customer.yaml", "--private-dir", "C:/guardon/tmp/customer-evidence", "--condition", "C"],
      "cwd": "C:/guardon",
      "env": {"PYTHONPATH": "C:/guardon/src;C:/guardon/shared"}
    }
  }
}`,
  },
  {
    id: "evidence",
    title: "09 · Evidence 조회",
    status: "검증됨 · 합성 요청",
    text: "절대 경로의 새 폴더를 사용합니다. 예제는 정상·차단 run과 비공개 SQLite Evidence를 만듭니다. run_id/trace_id와 실행·출력 여부를 함께 확인하세요. 초기 연결 실패·미등록 Proxy 요청에는 Runtime Evidence가 없을 수 있습니다. 원문 DB를 공개 업로드하지 마세요.",
    code: `& $py examples/customer/show_evidence.py --keep "$PWD/tmp/customer-evidence-review"`,
  },
  {
    id: "troubleshoot",
    title: "10 · 오류 해결 · 안전한 종료",
    status: "보호 유지",
    text: "ModuleNotFoundError: 저장소 루트와 PYTHONPATH를 확인합니다. 연결 실패: command/cwd, 준비한 파일, stderr를 확인합니다. Live timeout은 성공 Replay로 대체하지 않습니다. Ctrl+C 후 자식 프로세스와 lifecycle의 정리 상태를 확인하세요. active.lock이나 unsafe lifecycle은 무조건 삭제하지 않습니다. 이미 실행한 Tool은 취소·출력 차단으로 롤백되지 않습니다. 강화 Gateway Playground의 allocator/파일 잠금은 Windows 전용입니다. macOS의 LOCALAPPDATA를 임의로 만들지 마세요.",
  },
] as const;
