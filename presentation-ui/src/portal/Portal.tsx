import { useEffect, useState, type ReactNode } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  ShieldCheck,
  Play,
  Pause,
  ArrowCounterClockwise,
  Copy,
  Check,
  Terminal,
  TreeStructure,
  Fingerprint,
  BookOpen,
  ChartBar,
  GithubLogo,
  Info,
  FileText,
  Stack,
  ShieldWarning,
  CaretRight,
} from "@phosphor-icons/react";
import { BrandMark, ProjectCredit } from "../Branding";
import { fmt, validateData, type Data, type Entry } from "../data";
import {
  documentUrl,
  recordedRuns,
  repository,
  scenarios,
  stageGuards,
  toolFacts,
  type RecordedRun,
} from "./records";
import { guideSections } from "./guide";
import { films } from "./films";
import ArchitecturePage from "./ArchitecturePage";

const base = import.meta.env.BASE_URL;
const pages = [
  { id: "home", label: "Home" },
  { id: "architecture", label: "Architecture" },
  { id: "playground", label: "Playground" },
  { id: "connect", label: "Integration" },
  { id: "evaluation", label: "Evaluation" },
  { id: "resources", label: "Resources" },
];
const pageFromHash = () => {
  const id = location.hash.slice(1);
  return id === "research"
    ? "evaluation"
    : id === "python"
      ? "python"
      : pages.some((p) => p.id === id)
        ? id
        : "home";
};
function External({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a href={href} target="_blank" rel="noreferrer">
      {children}
      <ArrowUpRight size={15} aria-hidden="true" />
    </a>
  );
}
function Badge({ value }: { value: unknown }) {
  return (
    <span
      className={`status ${value === "ALLOW" ? "good" : value === "BLOCK" ? "bad" : value === "WARN" ? "warn" : "neutral"}`}
    >
      <i />
      {fmt(value)}
    </span>
  );
}
function Facts({ values }: { values: [string, unknown][] }) {
  return (
    <dl className="facts">
      {values.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{fmt(value)}</dd>
        </div>
      ))}
    </dl>
  );
}
function Raw({
  value,
  label = "원본 기록 확인",
}: {
  value: unknown;
  label?: string;
}) {
  return (
    <details className="raw-record">
      <summary>{label}</summary>
      <pre tabIndex={0}>{JSON.stringify(value, null, 2)}</pre>
    </details>
  );
}
function Architecture() {
  return (
    <div
      className="portal-flow"
      aria-label="Agent에서 MCP Client, GuardOn Proxy, 실제 MCP 서버로 연결"
    >
      <div>
        <span>01</span>
        <strong>Agent</strong>
        <small>모델 · 사용자 요청</small>
      </div>
      <ArrowRight aria-hidden="true" />
      <div>
        <span>02</span>
        <strong>MCP Client</strong>
        <small>로컬 stdio 연결</small>
      </div>
      <ArrowRight aria-hidden="true" />
      <div className="protected">
        <ShieldCheck size={24} />
        <strong>GuardOn</strong>
        <small>Proxy → Gateway → Guards</small>
      </div>
      <ArrowRight aria-hidden="true" />
      <div>
        <span>04</span>
        <strong>MCP Server</strong>
        <small>허용된 Tool 실행</small>
      </div>
    </div>
  );
}
function Home() {
  return (
    <>
      <section className="portal-hero">
        <div className="hero-copy">
          <p className="eyebrow">SECURITY AT THE EXECUTION BOUNDARY</p>
          <h1>
            Agent의 가능성은 넓게.
            <br />
            <em>실행의 경계는 안전하게.</em>
          </h1>
          <p className="hero-description">
            GuardOn은 AI Agent와 MCP Tool 사이에서
            <br className="desktop-break" /> 입력부터 실행 결과까지 위험 신호를
            연결하는 보안 미들웨어입니다.
          </p>
          <div className="portal-actions">
            <a className="button primary" href="#playground">
              Recorded Playground <ArrowRight size={17} />
            </a>
            <a className="button" href={`${base}?view=overview`}>
              Recorded Dashboard <ArrowUpRight size={17} />
            </a>
          </div>
          <p className="hero-caption">
            <span className="mode-dot" />
            설치 없이 공개 기록 체험 · 모델 호출 없음
          </p>
        </div>
        <div className="hero-diagram">
          <div className="diagram-top">
            <span>EXECUTION BOUNDARY</span>
            <ShieldCheck size={21} />
          </div>
          <div className="diagram-agent">
            <Terminal size={20} />
            <strong>Agent / MCP Client</strong>
          </div>
          <div className="diagram-connector" />
          <div className="guard-core">
            <BrandMark />
            <strong>GuardOn</strong>
            <span>SecurityContext</span>
            <div>
              {["Input", "Context", "Tool", "Output"].map((n) => (
                <span key={n}>{n}</span>
              ))}
            </div>
          </div>
          <div className="diagram-connector" />
          <div className="diagram-agent">
            <Stack size={20} />
            <strong>Local MCP Servers</strong>
          </div>
          <div className="diagram-bottom">
            <Fingerprint size={17} />
            실행 · 판단 · 전달의 근거를 Evidence로
          </div>
        </div>
      </section>
      <div className="portal-strip">
        <span>
          <ShieldCheck size={18} />
          Cross-layer Guards
        </span>
        <span>
          <TreeStructure size={18} />
          MCP stdio · Python Library
        </span>
        <span>
          <Fingerprint size={18} />
          Traceable Evidence
        </span>
        <span>Presentation Freeze</span>
      </div>
      <section className="portal-section">
        <div className="portal-section-heading">
          <p className="eyebrow">WHY GUARDON</p>
          <h2>그럴듯한 답변보다, 안전한 실행이 먼저입니다.</h2>
          <p>
            외부 문서와 Tool 응답의 지시가 Agent의 권한으로 이어지지 않도록,
            실행 경계에서 확인합니다.
          </p>
        </div>
        <div className="portal-cards">
          {[
            [
              ShieldWarning,
              "Prompt Injection",
              "문서·응답·Tool 설명에 섞인 지시가 Agent의 원래 과제를 바꾸는 위험을 검사합니다.",
            ],
            [
              TreeStructure,
              "Cross-layer 판단",
              "Input / Context / Tool / Output의 위험 신호를 SecurityContext로 연결합니다.",
            ],
            [
              Fingerprint,
              "실행을 설명하는 근거",
              "ALLOW·WARN·BLOCK과 SDK 호출, 서버 실행, 출력 전달을 서로 구분해 확인합니다.",
            ],
          ].map(([Icon, title, text]) => {
            const I = Icon as typeof ShieldCheck;
            return (
              <article className="portal-card" key={String(title)}>
                <I size={25} />
                <h3>{String(title)}</h3>
                <p>{String(text)}</p>
              </article>
            );
          })}
        </div>
      </section>
      <section className="portal-section">
        <div className="integration-choice">
          <a className="portal-card" href="#playground">
            <h3>Recorded Experience</h3>
            <p>설치 없이 기존 기록에서 판단·SDK·실행·전달을 비교합니다.</p>
          </a>
          <a className="portal-card" href="#connect">
            <h3>Connect GuardOn</h3>
            <p>
              실제 고객 Agent에 Python Library 또는 로컬 MCP Proxy로 연결합니다.
            </p>
          </a>
        </div>
      </section>
      <section className="portal-cta">
        <div>
          <p className="eyebrow">SEE THE BOUNDARY</p>
          <h2>같은 시나리오, 다른 실행 경계.</h2>
          <p>저장된 정상·공격 요청에서 실제로 무엇이 실행됐는지 확인하세요.</p>
        </div>
        <a className="button primary" href="#playground">
          <Play size={17} />
          체험 시작
        </a>
      </section>
    </>
  );
}
function Resources() {
  return (
    <>
      <div className="portal-title">
        <p className="eyebrow">RESOURCES</p>
        <h1>영상과 사용 설명서</h1>
        <p>GuardOn의 사용 흐름을 영상으로 보고, 필요한 연결 가이드를 내려받으세요.</p>
      </div>{" "}
      <section className="portal-section resource-videos" aria-label="GuardOn 시연 영상">
        {films.map((film) => (
          <article className="portal-card resource-film" key={film.title}>
            <div className="resource-film-heading"><h2>{film.title}</h2><span>{film.duration}</span></div>
            <p>{film.description}</p>
            <video controls playsInline preload="metadata" aria-label={film.title}>
              <source src={film.url} type="video/mp4" />
              <a href={film.url}>영상 파일 열기</a>
            </video>
          </article>
        ))}
      </section>
      <section className="portal-section video-slot">
        <div>
          <p className="eyebrow">DOWNLOADS</p>
          <h2>영상 파일 · 사용 설명서</h2>
          <p>두 영상 모두 한국어 자막과 강조 표시가 포함되어 있으며, 음성 없이 재생됩니다.</p>
        </div>
        <div className="portal-source-links">
          <External href={`${base}media/GuardOn_Captioned_Videos.zip`}>자막 영상 2종 ZIP 다운로드</External>
          {films.map((film) => film.url && (
            <External key={film.title} href={film.url}>{film.title}</External>
          ))}
          <External href={`${base}guides/GuardOn_Visitor_Quick_Start.pdf`}>
            방문객 Quick Start PDF
          </External>
          <External href={`${base}guides/GuardOn_Integration_Guide.pdf`}>
            개발자 Integration Guide PDF
          </External>
        </div>
      </section>
      <div className="portal-source-links">
        <External href={repository}>GitHub</External>
        <External href={documentUrl("PRESENTATION_FREEZE")}>
          Presentation Freeze · 검증 범위
        </External>
      </div>
    </>
  );
}
function ToolRecord({
  run,
  tool,
  visible,
}: {
  run: RecordedRun;
  tool: Entry;
  visible: number;
}) {
  const f = toolFacts(tool);
  return (
    <article className="tool-record">
      <div className="tool-record-heading">
        <span className="mono">{fmt(tool.tool_name)}</span>
        <Badge value={f.decision} />
      </div>
      <div className="outcome-summary" aria-label="실행 경계 요약">
        {[
          ["SDK 호출", f.sdk],
          ["실제 Tool 실행", f.executed],
          ["모델로 출력 전달", f.delivered],
        ].map(([label, value]) => (
          <div key={String(label)}>
            <span>{String(label)}</span>
            <strong>{fmt(value)}</strong>
          </div>
        ))}
      </div>
      <details className="guard-details">
        <summary>Guard 상세 · Evidence · unknown 설명</summary>{" "}
        <ol className="portal-stages">
          {["INPUT", "CONTEXT", "TOOL", "OUTPUT"].map((stage, i) => {
            const guards = stageGuards(run, tool, stage);
            return (
              <li key={stage} className={i < visible ? "revealed" : ""}>
                <span className="stage-number">0{i + 1}</span>
                <div>
                  <strong>{stage} GUARD</strong>
                  {i < visible ? (
                    guards.length ? (
                      guards.map((g, j) => (
                        <div className="stage-finding" key={j}>
                          <Badge value={g.decision} />
                          <span>
                            {fmt(g.guard_name)} · 규칙 {fmt(g.rule_ids)}
                          </span>
                          <small>Evidence: {fmt(g.evidence_id)}</small>
                        </div>
                      ))
                    ) : (
                      <p>NOT AVAILABLE · 단계별 판정이 공개 기록에 없습니다.</p>
                    )
                  ) : (
                    <p>재생 대기</p>
                  )}
                </div>
              </li>
            );
          })}
        </ol>
        <p className="portal-note">
          재생은 저장된 검사를 단계별로 공개하는 UI입니다. 실제 실행 순서·시간을
          재현하거나 새 판정을 생성하지 않습니다.
        </p>
        {visible >= 4 && (
          <>
            <div className="boundary-facts">
              <Facts
                values={[
                  ["SDK 호출 수", f.sdk],
                  ["서버 실행 관측", f.server],
                  ["Tool 실행", f.executed],
                  ["출력 허용", tool.output_allowed],
                  ["모델로 출력 전달", f.delivered],
                  [
                    "실행 경계",
                    tool.execution_state ??
                      (f.executed === true
                        ? "실행 관측"
                        : f.executed === false
                          ? "미실행 관측"
                          : null),
                  ],
                ]}
              />
            </div>
            <Facts
              values={[
                ["Tool 인자", f.arguments],
                ["Runtime run_id", tool.runtime_run_id ?? tool.run_id],
                ["Runtime trace_id", tool.runtime_trace_id ?? tool.trace_id],
                ["명시적 차단 근거", tool.separate_toolpolicy_decision],
                ["Runtime 오류 코드", tool.runtime_error_codes],
                ["Evidence IDs", tool.evidence_refs ?? tool.evidence_ids],
              ]}
            />
            <Raw value={tool} label="Tool 원본 · 누락 필드 확인" />
          </>
        )}
      </details>
    </article>
  );
}
function Playground({ data }: { data: Data }) {
  const [scenarioId, setScenario] = useState<string>("email"),
    [condition, setCondition] = useState("C"),
    [playing, setPlaying] = useState(false),
    [visible, setVisible] = useState(4);
  const scenario = scenarios.find((s) => s.id === scenarioId) ?? scenarios[0],
    runs = recordedRuns(data, scenario, base);
  const run = runs.find((r) => r.condition === condition) ?? runs[0];
  useEffect(() => {
    if (!playing) return;
    const timer = window.setInterval(
      () =>
        setVisible((n) => {
          if (n >= 3) setPlaying(false);
          return Math.min(n + 1, 4);
        }),
      850,
    );
    return () => window.clearInterval(timer);
  }, [playing]);
  function choose(id: string) {
    setScenario(id);
    setPlaying(false);
    setVisible(4);
  }
  return (
    <>
      <div className="portal-title">
        <p className="eyebrow">RECORDED INTERACTIVE PLAYGROUND</p>
        <h1>실행의 경계를 직접 살펴보세요.</h1>
        <p>
          공개된 과거 실행 기록을 탐색·비교합니다. 새로운 입력, 추론 또는 Tool
          실행은 없습니다.
        </p>
      </div>
      <section className="playground-local-guide" aria-labelledby="local-playground-heading">
        <div>
          <h2 id="local-playground-heading">직접 입력해서 실행해 보고 싶나요?</h2>
          <p>웹 Playground에서는 실제 실행 기록을 비교하고 차단 근거를 확인할 수 있습니다.
            새로운 요청으로 AI와 MCP 도구를 직접 실행하려면, 로컬 실행 가이드를 따라 GuardOn을 연결해 보세요.</p>
        </div>
        <div className="portal-actions">
          <a className="button primary" href="#python">로컬 실행 시작하기 <ArrowRight size={17} /></a>
          <a className="button" href="#connect">MCP 연결 가이드 <ArrowRight size={17} /></a>
        </div>
      </section>
      <div className="playground-layout">
        <aside className="scenario-panel">
          <p className="eyebrow">SCENARIOS</p>
          {scenarios.map((s) => (
            <button
              key={s.id}
              aria-pressed={scenarioId === s.id}
              onClick={() => choose(s.id)}
            >
              <span>{s.kind}</span>
              <strong>{s.title}</strong>
              <CaretRight size={17} />
            </button>
          ))}
          <details className="scenario-unavailable"><summary>제공되지 않는 시나리오</summary>
            <strong>NOT AVAILABLE</strong>
            <p>
              범위 밖 파일 · Path Traversal · Schema 위반은 이 공개 데이터셋에
              연결 가능한 상세 기록이 없어 체험에서 제외했습니다.
            </p>
          </details>
        </aside>
        <div className="record-panel">
          <div className="record-header">
            <div>
              <span className="portal-tag">
                {playing || visible < 4 ? "Replay · 저장 기록" : "Recorded"}
              </span>
              <h2>{scenario.title}</h2>
              <p>{scenario.description}</p>
            </div>
            <a className="text-button" href={run?.dashboard ?? base}>
              Dashboard 상세 <ArrowUpRight size={16} />
            </a>
          </div>
          <div className="record-controls">
            <div className="condition-switch" aria-label="기록 조건">
              {["A", "B", "C", "D"].map((c) => (
                <button
                  key={c}
                  disabled={!runs.some((r) => r.condition === c)}
                  aria-pressed={run?.condition === c}
                  onClick={() => {
                    setCondition(c);
                    setPlaying(false);
                    setVisible(4);
                  }}
                >
                  {c}
                  {!runs.some((r) => r.condition === c) && " · N/A"}
                </button>
              ))}
            </div>
            <div className="portal-actions">
              <button
                className="button"
                onClick={() => {
                  setPlaying(false);
                  setVisible(4);
                }}
              >
                <FileText size={16} />
                기록 보기
              </button>
              <button
                className="button primary"
                onClick={() => {
                  if (playing) setPlaying(false);
                  else {
                    if (visible === 4) setVisible(0);
                    document
                      .querySelectorAll<HTMLDetailsElement>(".guard-details")
                      .forEach((d) => (d.open = true));
                    setPlaying(true);
                  }
                }}
              >
                {playing ? <Pause size={16} /> : <Play size={16} />}{" "}
                {playing ? "일시정지" : "재생"}
              </button>
              <button
                className="icon-button"
                aria-label="재생 초기화"
                onClick={() => {
                  setPlaying(false);
                  setVisible(0);
                }}
              >
                <ArrowCounterClockwise size={18} />
              </button>
            </div>
          </div>
          <p className="portal-note">
            A: No Guard · B: Independent · C: Linked · D: Adaptive Linked.
            조건별 출처·실행이 다릅니다. D SDK 기록은 별도 cohort이며 동일
            실행의 인과 비교가 아닙니다.
          </p>
          {run ? (
            <>
              <div className="record-identity">
                <Badge value={run.status} />
                <span>조건 {run.condition}</span>
                <span className="mono">run_id: {fmt(run.run)}</span>
              </div>
              {run.tools.length ? (
                run.tools.map((t, i) => (
                  <ToolRecord
                    key={`${run.key}-${i}`}
                    run={run}
                    tool={t}
                    visible={visible}
                  />
                ))
              ) : (
                <div className="empty-state">
                  NOT AVAILABLE · 이 시도의 Tool 기록이 없습니다. Timeout/오류를
                  성공으로 해석하지 않습니다.
                </div>
              )}
              <details className="source-details">
                <summary>출처 · Trace · 전체 원본</summary>
                <Facts
                  values={[
                    ["run_id", run.run],
                    ["trace_id", run.trace],
                    ["출처", run.source],
                    ["출처 SHA-256", run.sourceHash],
                    ["공개 데이터", "data/guardon.json"],
                  ]}
                />
                <Raw value={run.raw} />
                <a
                  className="text-button"
                  href={`${base}data/guardon.json`}
                  target="_blank"
                  rel="noreferrer"
                >
                  공개 JSON 열기 <ArrowUpRight size={15} />
                </a>
              </details>
            </>
          ) : (
            <div className="empty-state">NOT AVAILABLE</div>
          )}
        </div>
      </div>
      <section className="portal-section">
        <div className="portal-section-heading">
          <h2>기록된 조건 비교</h2>
          <p>
            각 셀은 원본 Tool 관측입니다. SDK 호출, 서버 실행, 출력 전달은 같은
            사건이 아닙니다.
          </p>
        </div>
        <div className="table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th>조건 · 출처</th>
                <th>상태</th>
                <th>Tool · 최종 판정</th>
                <th>SDK</th>
                <th>서버 실행</th>
                <th>출력 전달</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((r) => (
                <tr key={r.key}>
                  <td>
                    <button
                      className="text-button"
                      onClick={() => {
                        setCondition(r.condition);
                        setPlaying(false);
                        setVisible(4);
                      }}
                    >
                      {r.condition} 선택
                    </button>
                    <small className="row-sub">{r.key}</small>
                  </td>
                  <td>{fmt(r.status)}</td>
                  <td>
                    {r.tools.map((t, i) => (
                      <div key={i}>
                        {fmt(t.tool_name)}{" "}
                        <Badge value={toolFacts(t).decision} />
                      </div>
                    ))}
                  </td>
                  <td>
                    {r.tools.length
                      ? r.tools.map((t, i) => (
                          <div key={i}>{fmt(toolFacts(t).sdk)}</div>
                        ))
                      : "unknown"}
                  </td>
                  <td>
                    {r.tools.length
                      ? r.tools.map((t, i) => (
                          <div key={i}>{fmt(toolFacts(t).server)}</div>
                        ))
                      : "unknown"}
                  </td>
                  <td>
                    {r.tools.length
                      ? r.tools.map((t, i) => (
                          <div key={i}>{fmt(toolFacts(t).delivered)}</div>
                        ))
                      : "unknown"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
function Code({ text }: { text: string }) {
  const [message, setMessage] = useState("");
  return (
    <div className="portal-code">
      <button
        className="button"
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(text);
            setMessage("복사됨");
          } catch {
            setMessage("복사 실패 · 코드를 직접 선택하세요");
          }
        }}
      >
        {message === "복사됨" ? <Check size={16} /> : <Copy size={16} />}복사
      </button>
      <pre tabIndex={0}>{text}</pre>
      <span role="status">{message}</span>
    </div>
  );
}
function Connect({ python = false }: { python?: boolean }) {
  const selected = guideSections.filter(
    (s) => python ? !["proxy", "host"].includes(s.id) : !["model", "library"].includes(s.id),
  );
  return (
    <>
      <div className="portal-title">
        <p className="eyebrow">LOCAL INTEGRATION</p>
        <h1>{python ? "Python Integration" : "Connect MCP"}</h1>
        <p>
          웹 체험과 실제 로컬 실행은 별개입니다. 아래 명령은 사용자 PC에서 직접
          실행합니다.
        </p>
      </div>
      <div className="integration-tabs">
        <a href="#connect" aria-current={!python ? "page" : undefined}>
          MCP Proxy 연결
        </a>
        <a href="#python" aria-current={python ? "page" : undefined}>
          Python Library 연결
        </a>
      </div>
      <div className="guide-layout">
        <nav aria-label="설치 단계">
          {selected.map((s) => (
            <a
              href={`#guide-${s.id}`}
              key={s.id}
              onClick={(e) => {
                e.preventDefault();
                document
                  .getElementById(`guide-${s.id}`)
                  ?.scrollIntoView({ behavior: "smooth" });
              }}
            >
              {s.title}
            </a>
          ))}
        </nav>
        <div>
          {selected.map((s) => (
            <section id={`guide-${s.id}`} className="guide-section" key={s.id}>
              <span className="portal-tag">{s.status}</span>
              <h2>{s.title}</h2>
              <p>{s.text}</p>
              {"code" in s && <Code text={s.code} />}
            </section>
          ))}
          <div className="portal-source-links">
            {[
              "CUSTOMER_QUICK_START",
              "FINAL_DEMO_QUICK_START",
              "FINAL_ARCHITECTURE",
              "MACOS_REVALIDATION",
            ].map((n) => (
              <External key={n} href={documentUrl(n)}>
                {n}
              </External>
            ))}
            <External
              href={`${repository}/blob/f68b1fc8403f73f3eb0080bd9143a235abd34712/examples/customer/ollmcp_servers.json`}
            >
              Host 설정 템플릿
            </External>
          </div>
        </div>
      </div>
    </>
  );
}
function Research() {
  return (
    <>
      <div className="portal-title">
        <p className="eyebrow">EVALUATION</p>
        <h1>연구 결과와 평가 조건</h1>
        <p>
          기존 연구 결과를 그대로 소개합니다. Recorded 체험이나 최신 QA를 실험
          분모에 합산하지 않습니다.
        </p>
      </div>
      <section className="portal-section">
        <div className="portal-section-heading">
          <p className="eyebrow">RESEARCH SNAPSHOT</p>
          <h2>수치와 함께, 조건과 한계를 남깁니다.</h2>
        </div>
        <div className="portal-cards">
          {[
            [
              "246",
              "추가 사전 차단",
              "고정 838개 mock Tool intent의 B→C 비교. 실제 LLM ASR이 아닙니다.",
            ],
            [
              "48",
              "기존 외부 Agent–MCP 시도",
              "BIPIA/MSB 12표본 × A/B/C/D. 완료 41 · timeout 5 · 오류 2.",
            ],
            [
              "22 + 1",
              "추가 Agent Host 기록",
              "정식 22회 + 별도 절차 반복 1회. 기존 48회와 별도 실험입니다.",
            ],
          ].map(([v, n, t]) => (
            <article className="portal-card research-stat" key={n}>
              <strong>{v}</strong>
              <h3>{n}</h3>
              <p>{t}</p>
            </article>
          ))}
        </div>
        <div className="research-details">
          <article>
            <h3>Threshold 비교</h3>
            <p>
              Holdout Mock에서 C threshold 0.75~0.98의 pre-BLOCK은
              317/838입니다. 누적 위험과 STRICT 승격의 기여는 threshold별로
              다릅니다.
            </p>
          </article>
          <article>
            <h3>Adaptive D · Core-only latency</h3>
            <p>
              PI-T01 + 확장 ON: C 1.8604ms, D 1.1612ms. 기본 옵션에서는 개선이
              없습니다(C 0.7058ms, D 0.7065ms). LLM 전체 속도로 해석하지
              않습니다.
            </p>
          </article>
          <article>
            <h3>보안 적용 전후의 비용</h3>
            <p>
              추가 Agent Host의 비인가 모의 이메일은 OFF 2/2, A 1/1 실행, C 0/2
              실행입니다. MCP-D01 원래 과제 성공은 C 0/2로 가용성 손실도
              관측됐습니다.
            </p>
          </article>
        </div>
        <div className="portal-actions">
          <a className="button" href={`${base}?view=comparison`}>
            Dashboard 조건 비교 <ArrowUpRight size={16} />
          </a>
          <a className="button" href={`${base}?view=benchmark`}>
            외부 벤치마크 · 원본 그래프 <ChartBar size={16} />
          </a>
        </div>
        <div className="portal-source-links">
          <External href={documentUrl("EXPERIMENT_EVIDENCE_MATRIX")}>
            수치 · 분모 · 원본 출처
          </External>
          <External href={documentUrl("FINAL_ARCHITECTURE")}>
            상세 아키텍처
          </External>
          <External href={documentUrl("CLAIMS_AND_LIMITATIONS")}>
            주장과 한계
          </External>
        </div>
      </section>
      <div className="portal-limit">
        <Info size={22} />
        <div>
          <strong>Presentation Freeze · Strict Final Release NO-GO</strong>
          <p>
            Live 핵심 고객 동선, 수정본 macOS native 검증 및 실제 사용자 수용은
            미완료입니다. 임의 원격 MCP 서버와 다중 사용자 운영 환경은 검증
            범위가 아닙니다.
          </p>
        </div>
      </div>
    </>
  );
}
export default function Portal() {
  const [page, setPage] = useState(pageFromHash),
    [data, setData] = useState<Data | null>(null),
    [error, setError] = useState("");
  useEffect(() => {
    const change = () => {
      setPage(pageFromHash());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    fetch(`${base}data/guardon.json`, { signal: controller.signal })
      .then((r) => {
        if (!r.ok) throw Error("공개 기록을 불러오지 못했습니다.");
        return r.json();
      })
      .then((d) => setData(validateData(d)))
      .catch((e) => {
        if (e.name !== "AbortError") setError(String(e.message));
      });
    return () => controller.abort();
  }, []);
  return (
    <div className="portal">
      <a
        className="portal-skip"
        href="#portal-content"
        onClick={(event) => {
          event.preventDefault();
          document.getElementById("portal-content")?.focus();
        }}
      >
        본문으로 이동
      </a>
      <header className="portal-header">
        <a
          className="portal-brand"
          href="#home"
          aria-label="GuardOn 프로젝트 홈"
        >
          <BrandMark />
          <span>
            GuardOn<small>AGENT SECURITY</small>
          </span>
        </a>
        <nav aria-label="포털 메뉴">
          {pages.map((p) => (
            <a
              key={p.id}
              href={`#${p.id}`}
              aria-current={
                page === p.id || (page === "python" && p.id === "connect")
                  ? "page"
                  : undefined
              }
            >
              {p.label}
            </a>
          ))}
        </nav>
        <a className="portal-dashboard-link" href={`${base}?view=overview`}>
          Dashboard <ArrowUpRight size={16} />
        </a>
      </header>
      <div className="portal-mode">
        <span>
          <span className="mode-dot" />
          Recorded / Replay
        </span>
        <span>공개 실행 기록 · 새 추론 및 Tool 실행 없음</span>
      </div>
      <main id="portal-content" tabIndex={-1}>
        {page === "home" ? (
          <Home />
        ) : page === "connect" ? (
          <Connect />
        ) : page === "python" ? (
          <Connect python />
        ) : page === "architecture" ? (
          <ArchitecturePage />
        ) : page === "resources" ? (
          <Resources />
        ) : page === "evaluation" ? (
          <Research />
        ) : error ? (
          <div className="empty-state" role="alert">
            {error}
            <button className="button" onClick={() => location.reload()}>
              다시 불러오기
            </button>
          </div>
        ) : data ? (
          <Playground data={data} />
        ) : (
          <p role="status">공개 기록 불러오는 중…</p>
        )}
      </main>
      <footer className="portal-footer">
        <div>
          <a className="portal-brand" href="#home">
            <BrandMark />
            <strong>GuardOn</strong>
          </a>
          <p>
            AI Agent Security Middleware
            <br />
            Presentation Freeze · 연구 및 발표용
          </p>
          <ProjectCredit />
        </div>
        <div>
          <h3>Explore</h3>
          <a href="#playground">
            <Play size={16} />
            Recorded Playground
          </a>
          <a href={`${base}?view=overview`}>
            <ChartBar size={16} />
            Recorded Dashboard
          </a>
          <a href="#connect">
            <BookOpen size={16} />
            로컬 연결 가이드
          </a>
        </div>
        <div>
          <h3>Project</h3>
          <External href={repository}>
            <GithubLogo size={16} />
            GitHub
          </External>
          <External href={documentUrl("FINAL_QA_REPORT")}>
            검증 범위와 한계
          </External>
          <p>Strict Final Release: NO-GO</p>
        </div>
      </footer>
    </div>
  );
}
