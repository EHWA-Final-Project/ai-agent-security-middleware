import {
  ArrowDown,
  ArrowRight,
  ShieldCheck,
  Fingerprint,
} from "@phosphor-icons/react";
import { documentUrl } from "./records";

const steps = [
  [
    "01",
    "Tool Discovery",
    "Gateway가 tools/list를 가져오고 Description을 검사해 격리 또는 중립화합니다.",
  ],
  [
    "02",
    "Tool 요청 · Schema",
    "Agent의 선택을 RuntimeRequest / Proxy tools/call로 받아 인자와 JSON Schema를 확인합니다.",
  ],
  [
    "03",
    "Guard · ToolPolicy",
    "제공된 입력·문서, Tool 허용 목록과 경로 정책을 평가합니다. Runtime Enforcement가 실행 여부를 결정합니다.",
  ],
  [
    "04",
    "MCP SDK 실행",
    "허용된 요청만 ClientSession tools/call을 통해 실제 로컬 서버에 전달합니다.",
  ],
  [
    "05",
    "Output 검사",
    "이미 실행한 Tool의 출력을 검사합니다. 출력 보류는 외부 실행의 롤백이 아닙니다.",
  ],
  [
    "06",
    "전달 · Evidence",
    "forward_output만 후속 모델에 전달하고 run_id/trace_id로 판단·실행·전달 근거를 남깁니다.",
  ],
];
export default function ArchitecturePage() {
  return (
    <>
      <div className="portal-title">
        <p className="eyebrow">ARCHITECTURE</p>
        <h1>GuardOn의 실행 구조</h1>
        <p>코어 검사, 실행 통제, MCP 연결과 Evidence의 책임을 구분합니다.</p>
      </div>
      <section
        className="architecture-system"
        aria-label="전체 시스템 아키텍처"
      >
        <div className="arch-lane">
          <span>고객 프로세스</span>
          <strong>AI Agent / MCP Client</strong>
          <p>모델 호출 · Tool 선택</p>
        </div>
        <ArrowDown className="arch-arrow" />
        <div className="arch-boundary">
          <header>
            <ShieldCheck size={23} />
            <h2>GuardOn Gateway</h2>
            <span>Discovery · 세션 · 수명주기</span>
          </header>
          <div className="arch-runtime">
            <div className="arch-box">
              <strong>RuntimeAdapter</strong>
              <p>요청 정규화 · Runtime Orchestrator</p>
            </div>
            <ArrowDown className="arch-arrow" />
            <div className="arch-core">
              <div className="arch-box">
                <strong>Plugin Manager / Guard Registry</strong>
                <p>Guard 구성 · Orchestrator로 검사 연결</p>
              </div>
              <div className="arch-guards">
                {["Input", "Context", "Tool", "Output"].map((x) => (
                  <div key={x}>
                    <strong>{x} Guard</strong>
                    <small>판정 · 위험 신호</small>
                  </div>
                ))}
              </div>
              <div className="arch-context">
                <strong>SecurityContext ↔ Orchestrator</strong>
                <span>
                  위험 누적 · findings · 검사 mode · 단계 간 신호 공유
                </span>
              </div>
            </div>
            <ArrowDown className="arch-arrow" />
            <div className="arch-box">
              <strong>Runtime Enforcement</strong>
              <p>ToolPolicy · Schema · 실행 전 차단 / 실행 후 출력 통제</p>
            </div>
          </div>
        </div>
        <div className="arch-bottom">
          <div className="arch-lane">
            <strong>MCP ClientSession → MCP Server</strong>
            <p>실제 tools/call · 로컬 stdio 자식 프로세스</p>
          </div>
          <div className="arch-lane">
            <Fingerprint size={22} />
            <strong>비공개 SQLite Evidence</strong>
            <p>Evaluation / Replay → Recorded Dashboard</p>
          </div>
        </div>
      </section>
      <section className="portal-section">
        <div className="portal-section-heading">
          <h2>고객 적용 위치</h2>
          <p>
            두 방식 모두 실제 MCP 서버와 연결하지만 전달받는 문맥과 프로세스
            경계가 다릅니다.
          </p>
        </div>
        <div className="integration-choice">
          <article className="portal-card">
            <h3>Python Library</h3>
            <div className="arch-stack">
              <span>Agent 프로세스</span>
              <strong>Agent → GatewayHost.arun(request)</strong>
              <ArrowDown />
              <strong>Runtime / Guards → 내부 MCP Client</strong>
              <ArrowDown />
              <span>자식 프로세스: 실제 로컬 MCP Server</span>
            </div>
            <p>
              Agent가 제공한 입력·문서를 Tool 후보 단계에서 검사합니다.
              직접·최종 생성 답변 전체를 검사하는 구조가 아닙니다.
            </p>
            <a className="text-button" href="#python">
              Python Integration <ArrowRight size={15} />
            </a>
          </article>
          <article className="portal-card">
            <h3>MCP Proxy</h3>
            <div className="arch-stack">
              <span>고객 Agent의 MCP Client</span>
              <ArrowDown />
              <strong>별도 GuardOn Proxy 프로세스</strong>
              <strong>Gateway / Guards / 내부 MCP Client</strong>
              <ArrowDown />
              <span>자식 프로세스: 실제 로컬 MCP Server</span>
            </div>
            <p>
              Host가 stdio Proxy를 시작합니다. Proxy는 원본 사용자 입력이나 전체
              Agent Context를 자동으로 알지 못합니다.
            </p>
            <a className="text-button" href="#connect">
              Connect MCP <ArrowRight size={15} />
            </a>
          </article>
        </div>
      </section>
      <section className="portal-section">
        <div className="portal-section-heading">
          <h2>실제 보안 처리 흐름</h2>
          <p>
            실행 전 BLOCK이면 SDK 호출을 하지 않습니다. 호출 후에는 출력 전달을
            별도로 통제합니다.
          </p>
        </div>
        <ol className="security-flow">
          {steps.map(([n, title, text]) => (
            <li key={n}>
              <span>{n}</span>
              <div>
                <h3>{title}</h3>
                <p>{text}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>
      <section className="portal-section">
        <div className="portal-section-heading">
          <h2>Cross-layer: B / C / D</h2>
          <p>SecurityContext의 누적 위험은 보정된 공격 성공 확률이 아닙니다.</p>
        </div>
        <div className="portal-cards">
          {[
            [
              "B",
              "Independent",
              "각 Guard가 독립 판단. 이전 단계의 위험 누적 없이 비교합니다.",
            ],
            [
              "C",
              "Linked",
              "단계별 findings와 누적 위험을 공유합니다. STRICT 승격과 실행 통제로 이어집니다.",
            ],
            [
              "D",
              "Adaptive Linked",
              "FAST로 시작해 위험 신호에서 STANDARD로 승격합니다. 필수 ToolPolicy와 fail-closed는 유지합니다.",
            ],
          ].map(([id, title, text]) => (
            <article className="portal-card" key={id}>
              <span className={`condition cond-${id}`}>{id}</span>
              <h3>{title}</h3>
              <p>{text}</p>
            </article>
          ))}
        </div>
        <p className="portal-note">
          A는 No Guard이며 서버 자체 allowlist는 남습니다. 원래 서버로 직접
          연결하는 OFF와 다릅니다.
        </p>
        <a
          className="text-button"
          href={documentUrl("FINAL_ARCHITECTURE")}
          target="_blank"
          rel="noreferrer"
        >
          구현 근거 · 상세 아키텍처 원문
        </a>
      </section>
    </>
  );
}
