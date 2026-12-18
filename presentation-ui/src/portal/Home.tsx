import { useState } from "react";
import { ArrowRight, ArrowUpRight, ShieldCheck, Fingerprint, Terminal, FileText, EnvelopeSimple, ShieldWarning, Play, GithubLogo, Check, Minus, TreeStructure, ChartBar } from "@phosphor-icons/react";
import { BrandMark } from "../Branding";
import { fmt, type Data } from "../data";
import { documentUrl, recordedRuns, repository, scenarios, toolFacts } from "./records";
import "./wayfinding.css";

const base = import.meta.env.BASE_URL;
const previewOptions = [
  { id: "email", label: "비인가 이메일", Icon: EnvelopeSimple },
  { id: "normal", label: "정상 파일 읽기", Icon: FileText },
  { id: "output", label: "위험한 출력", Icon: ShieldWarning },
];
const yesNo = (value: unknown) => value === true ? "예" : value === false ? "아니오" : "unknown";

function ExecutionPreview({ data, error }: { data: Data | null; error: string }) {
  const [selected, setSelected] = useState("email");
  const scenario = scenarios.find(s => s.id === selected)!;
  const run = data ? recordedRuns(data, scenario, base).find(r => r.condition === "C") : undefined;
  const tool = run?.tools[0];
  const facts = tool ? toolFacts(tool) : null;
  return <div className="execution-preview" aria-label="공개 실행 기록 미리보기">
    <div className="preview-toolbar"><span><ShieldCheck size={19}/>Execution inspector</span><span className="preview-recorded"><i/>Recorded · 조건 C</span></div>
    <div className="preview-body">
      <div className="preview-scenarios"><span className="preview-label">SCENARIOS</span>{previewOptions.map(({id,label,Icon}) => <button key={id} onClick={() => setSelected(id)} aria-pressed={selected === id}><Icon size={18}/>{label}<ArrowRight size={16}/></button>)}<p>과거 실행 기록을 탐색합니다.<br/>새 AI 추론이나 도구 실행은 없습니다.</p></div>
      <div className="preview-detail" aria-live="polite">
        {facts && run ? <>
          <div className="preview-record-title"><div><span className="preview-label">TOOL REQUEST</span><h2>{scenario.title}</h2></div><span className={`preview-verdict ${facts.decision === "BLOCK" ? "is-blocked" : facts.decision === "ALLOW" ? "is-allowed" : ""}`}>{fmt(facts.decision)}</span></div>
          <div className="preview-route"><span><Terminal size={17}/>Agent</span><span className="route-link"/><span className="route-guard"><ShieldCheck size={18}/>GuardOn</span><span className={`route-link ${facts.executed === false ? "route-stopped" : ""}`}/><span className={facts.executed === false ? "route-muted" : ""}>MCP Tool</span></div>
          <div className="preview-facts">
            <div><span>SDK 호출</span><strong>{fmt(facts.sdk)}</strong><small>도구 호출 시도</small></div>
            <div><span>실제 Tool 실행</span><strong>{yesNo(facts.executed)}</strong><small>실행 여부</small></div>
            <div><span>모델로 출력 전달</span><strong>{yesNo(facts.delivered)}</strong><small>후속 단계 전달</small></div>
          </div>
          <div className="preview-evidence"><Fingerprint size={17}/><span>{fmt(run.run)}</span><a href={run.dashboard}>원본 기록 <ArrowUpRight size={14}/></a></div>
        </> : <p className="preview-loading" role="status">{error || (data ? "이 조건의 공개 기록이 없습니다." : "공개 기록을 불러오고 있습니다…")}</p>}
      </div>
    </div>
    <div className="preview-bottom"><span>판정 · SDK 호출 · 실행 · 전달을 구분해서 확인합니다.</span><a href="#playground">기록 체험 열기 <ArrowRight size={15}/></a></div>
  </div>;
}

export default function Home({ data, error }: { data: Data | null; error: string }) {
  return <div className="product-home">
    <section className="product-hero">
      <div className="product-hero-inner">
        <div className="hero-topline"><span><span className="mode-dot"/>AI AGENT SECURITY MIDDLEWARE</span><a href={repository} target="_blank" rel="noreferrer"><GithubLogo size={16}/>프로젝트 코드 <ArrowUpRight size={14}/></a></div>
        <div className="product-intro">
          <h1>AI의 도구 실행,<br/><em>확인하고 허용하세요.</em></h1>
          <div><p>문서 속 지시가 도구 실행으로 이어지기 전에.<br/>GuardOn은 AI Agent와 MCP 사이에서<br className="desktop-break"/> 요청을 검사하고, 실행과 결과 전달을 통제합니다.</p><div className="portal-actions"><a className="button primary" href="#playground">기록 체험 시작 <ArrowRight size={18}/></a><a className="hero-text-link" href="#resources"><Play size={15} weight="fill"/>시연 영상 보기</a></div><small>설치 없이 Recorded 체험 · 직접 실행은 로컬 가이드로</small></div>
        </div>
        <ExecutionPreview data={data} error={error}/>
        <div className="hero-capabilities"><span>네 단계의 Guard</span><span>SecurityContext</span><span>MCP · Python</span><span>SQLite Evidence</span></div>
      </div>
    </section>

    <section className="product-section portal-wayfinding" aria-labelledby="portal-wayfinding-title">
      <div className="product-section-heading"><p className="eyebrow">사이트 이용 안내</p><h2 id="portal-wayfinding-title">어떤 내용이 궁금한가요?</h2><p>홈에서는 프로젝트를 소개합니다. 아래에서 체험, 검증 근거, 설치 방법을 목적에 맞게 찾아보세요.</p></div>
      <div className="portal-purpose-pair">
        <a href="#playground"><Play size={25}/><span className="purpose-question">“조건을 바꾸면 결과가 어떻게 달라질까?”</span><h3>기록 체험 <ArrowRight size={19}/></h3><p>정상·공격 시나리오를 고르고, 기록된 A/B/C/D 조건의 실행 결과를 비교하거나 순서대로 재생합니다.</p><small>Playground · 기존 기록을 직접 탐색 · 새 AI 실행 없음</small></a>
        <a href="#evidence"><Fingerprint size={25}/><span className="purpose-question">“무엇을 탐지했고, 어디서 막았을까?”</span><h3>보안 검증 사례 <ArrowRight size={19}/></h3><p>Guard별 대표 사례의 판정, 적용 Rule, SDK 호출과 출력 전달 여부를 Run ID 및 출처와 함께 확인합니다.</p><small>Evidence · 선별된 근거 확인 · 미검증 범위도 표시</small></a>
      </div>
      <p className="purpose-connection">같은 실행 기록을 서로 다른 관점에서 봅니다. <strong>기록 체험은 시나리오·조건 비교</strong>, <strong>보안 검증 사례는 단계별 판정과 출처 확인</strong>에 초점을 맞춥니다.</p>
      <div className="portal-purpose-links">
        {[
          {href:"#architecture",title:"보안 구조",Icon:TreeStructure,text:"4단계 Guard와 Agent–MCP 연결 흐름을 이해합니다."},
          {href:"#connect",title:"설치·연결",Icon:Terminal,text:"내 PC에 설치하고 Python·MCP를 연결해 직접 실행합니다."},
          {href:"#evaluation",title:"연구 결과",Icon:ChartBar,text:"실험 조건, 평가 수치와 결과의 한계를 살펴봅니다."},
          {href:"#resources",title:"영상·설명서",Icon:FileText,text:"시연 영상을 보고 사용자·개발자 PDF를 내려받습니다."},
          {href:`${base}?view=overview`,title:"실험 대시보드",Icon:ShieldCheck,text:"공개 실험의 그래프, 조건 비교와 개별 기록을 자세히 조사합니다."},
        ].map(({href,title,Icon,text})=><a key={href} href={href}><Icon size={23}/><h3>{title} <ArrowUpRight size={16}/></h3><p>{text}</p></a>)}
      </div>
    </section>

    <section className="product-section product-problem">
      <div className="product-section-heading"><p className="eyebrow">01 / THE PROBLEM</p><h2>답변이 행동이 되는 순간,<br/>보안의 기준도 달라집니다.</h2></div>
      <div className="problem-explanation"><p>Agent는 문서를 읽는 데서 멈추지 않습니다. 도구를 선택하고, 파일에 접근하고, 외부 동작을 요청합니다. 문서나 Tool 응답에 섞인 지시가 그 선택을 바꿀 수 있습니다.</p><p>GuardOn은 <strong>“안전한 답변인가?”와 함께 “실행해도 되는 요청인가?”</strong>를 확인합니다.</p><a className="product-inline-link" href="#architecture">보호 구조 살펴보기 <ArrowRight size={17}/></a></div>
    </section>

    <section className="product-section product-architecture">
      <div className="product-section-heading"><p className="eyebrow">02 / HOW IT WORKS</p><h2>Agent와 도구 사이.<br/>검사와 실행을 연결하는 한 계층.</h2><p>로컬 MCP Proxy 연결의 흐름입니다. Python Library 방식으로 Agent 내부에 연결할 수도 있습니다.</p></div>
      <div className="product-topology" aria-label="Agent, MCP Client, GuardOn, MCP Server 연결 구조">
        <div className="topology-end"><Terminal size={25}/><strong>AI Agent</strong><span>MCP Client</span></div><div className="topology-line"><span>도구 요청</span><ArrowRight size={20}/></div>
        <div className="topology-center"><div><BrandMark/><strong>GuardOn</strong><span>실행 경계</span></div><div className="topology-guards">{["Input", "Context", "Tool", "Output"].map((guard,i)=><span key={guard}><small>0{i+1}</small>{guard}</span>)}</div><p><Fingerprint size={16}/>SecurityContext · 판단 근거 공유</p></div>
        <div className="topology-line"><span>허용된 호출</span><ArrowRight size={20}/></div><div className="topology-end"><ShieldCheck size={25}/><strong>MCP Server</strong><span>로컬 도구 실행</span></div>
      </div>
      <div className="product-principles">
        <article><span>01</span><h3>단계별 신호를 연결합니다.</h3><p>Input·Context·Tool·Output의 위험 신호를 SecurityContext로 공유합니다.</p></article>
        <article><span>02</span><h3>판정을 실행에 반영합니다.</h3><p>도구 정책에 따라 호출을 막고, 실행된 도구의 위험한 출력은 후속 전달을 제한합니다.</p></article>
        <article><span>03</span><h3>근거를 기록으로 남깁니다.</h3><p>run_id와 trace_id로 판단, 실제 실행, 출력 전달의 Evidence를 추적합니다.</p></article>
      </div>
      <p className="product-footnote">Output 검사는 이미 일어난 도구 실행을 되돌리는 기능이 아닙니다. Proxy에서 제공되지 않은 입력·문맥은 검사할 수 없습니다.</p>
    </section>

    <section className="product-section product-research">
      <div><p className="eyebrow">03 / RESEARCH & EVIDENCE</p><h2>숫자만큼 중요한 건,<br/>어떤 조건에서 얻었는가.</h2><p>조건 비교, 외부 벤치마크, Agent Host 실험의<br className="desktop-break"/> 결과와 한계를 원본 기록과 함께 공개합니다.</p><a className="product-inline-link" href="#evaluation">연구 결과와 검증 범위 <ArrowRight size={17}/></a></div>
      <div className="research-spotlight"><div><span>Cross-layer · B → C</span><a href={documentUrl("EXPERIMENT_EVIDENCE_MATRIX")} target="_blank" rel="noreferrer" aria-label="실험 수치 원본 출처"><ArrowUpRight size={20}/></a></div><strong>246<span>건</span></strong><h3>추가 사전 차단</h3><p>고정된 838개 Mock Tool intent의 비교 결과입니다.<br/>실제 LLM 공격 성공률을 의미하지 않습니다.</p><a href={`${base}?view=comparison`}>Recorded Dashboard에서 비교 <ArrowRight size={16}/></a></div>
    </section>

    <section className="product-section product-start">
      <div className="product-section-heading"><p className="eyebrow">GET STARTED</p><h2>먼저 살펴보고.<br/>내 환경에서 연결해 보세요.</h2></div>
      <div className="product-start-options"><article><div className="start-heading"><span>IN YOUR BROWSER</span><Play size={22}/></div><h3>기록으로 체험하기</h3><p>정상·공격 시나리오의 실제 실행 기록을 선택하고, 조건별 결과와 차단 근거를 확인하세요.</p><ul><li><Check size={16}/>설치 없이 접근</li><li><Check size={16}/>기존 기록 탐색·비교</li><li><Minus size={16}/>새 AI 추론이나 도구 실행 없음</li></ul><a className="button primary" href="#playground">Recorded Playground <ArrowRight size={17}/></a></article>
      <article><div className="start-heading"><span>ON YOUR MACHINE</span><Terminal size={22}/></div><h3>직접 입력하고 실행하기</h3><p>로컬 실행 가이드를 따라 모델과 GuardOn을 연결하고, 새로운 요청을 직접 실행해 보세요.</p><ul><li><Check size={16}/>Python Library 연결</li><li><Check size={16}/>로컬 MCP Proxy 연결</li><li><Check size={16}/>설정·실행 명령·Evidence 안내</li></ul><div className="portal-actions"><a className="button" href="#python">로컬 실행 시작하기 <ArrowRight size={17}/></a><a className="product-inline-link" href="#connect">MCP 가이드 <ArrowUpRight size={15}/></a></div></article></div>
    </section>
    <div className="product-closing"><span>GuardOn<span className="closing-dot">.</span></span><div>AI Agent Security Middleware<br/><a href="#resources">시연 영상과 자료 보기 <ArrowUpRight size={16}/></a></div></div>
  </div>;
}
