import { useEffect, useState } from "react";
import { Prohibit, ArrowRight, Database, CheckCircle } from "@phosphor-icons/react";
import evidence from "../../public/data/evidence-cases.json";
import { repository } from "./records";
import "./evidence.css";

const names = ["Input", "Context", "Tool", "Output"];
const labels = ["정상 입력 검사", "오염된 설명 탐지", "실행 전 차단", "출력 전달 차단"];
const base = import.meta.env.BASE_URL;
const yes = (v: boolean | null) => v === null ? "미측정" : v ? "예" : "아니오";
const tone = (s: string) => s === "BLOCK" ? "ev-block" : s === "ALLOW" ? "ev-allow" : s === "WARN" ? "ev-warn" : "";
export default function Evidence() {
  const [selected, setSelected] = useState(1);
  const c = evidence.cases[selected];
  useEffect(() => { document.title = "GuardOn · 보안 검증 사례"; }, []);
  return <div className="evidence-page">
    <header className="portal-title ev-heading">
      <p className="eyebrow">RECORDED EVIDENCE</p>
      <h1>어디서 막았는지, 실행 기록으로 확인하세요.</h1>
      <p>탐지 판정부터 SDK 호출, 서버 실행, 모델로의 출력 전달까지.<br/>기존 검증 기록을 조회하는 화면이며 새로운 추론이나 도구 호출은 없습니다.</p>
      <p>이곳은 Guard별 대표 사례와 출처를 정리한 근거 페이지입니다. 시나리오와 조건을 직접 선택해 비교하려면 <a href="#playground">기록 체험</a>으로 이동하세요.</p>
    </header>
    <section className="ev-overview" aria-label="4단계 Guard 대표 사례">
      {names.map((name, i) => <button key={name} aria-pressed={selected === i} onClick={() => setSelected(i)}>
        <span>0{i + 1} · {name} Guard</span><strong>{labels[i]}</strong><small>{i === 0 ? "ALLOW 확인 · 공격 차단 미확보" : i === 1 ? "WARN 탐지 → Tool 단계 BLOCK" : i === 2 ? "BLOCK · SDK 호출 0" : "WARN → 정책 BLOCK · 전달 안 함"}</small>
      </button>)}
    </section>
    <article className="portal-card ev-case" aria-live="polite">
      <div className="ev-case-heading"><div><span className="ev-eyebrow">조건 {c.condition} · {c.mode}</span><h2>{c.title}</h2></div><strong className={`status ev-verdict ${c.decision === "BLOCK" ? "bad" : "good"}`}><i/>{c.decision}</strong></div>
      <p>{c.description}</p><code className="ev-scenario">Scenario · {c.scenario}</code>
      <div className="ev-flow" aria-label="Guard별 판정 흐름">{c.stages.map((s,i) => <div key={s.stage} className={tone(s.decision)}><span>{i+1}. {names[i]} Guard</span><strong>{s.decision}</strong><code>{s.rules.length ? s.rules.join(" · ") : s.decision === "미실행" ? "실행 전 차단으로 후속 단계 없음" : "발동 Rule 없음"}</code></div>)}</div>
      <div className="ev-metrics">
        <div><Database size={24}/><span>실제 MCP SDK 호출</span><strong>{c.sdk}<small> 회</small></strong></div>
        <div className={c.executed ? "ev-allow" : "ev-block"}>{c.executed ? <CheckCircle size={24}/> : <Prohibit size={24}/>}<span>서버 Tool 실행</span><strong>{yes(c.executed)}</strong></div>
        <div className={c.delivered ? "ev-allow" : "ev-block"}>{c.delivered ? <CheckCircle size={24}/> : <Prohibit size={24}/>}<span>Tool 결과 → 모델 전달</span><strong>{yes(c.delivered)}</strong></div>
      </div>
      <p className="ev-note">{c.note}</p>
      <section className="ev-detail"><h3>판정 근거와 기록 출처</h3><dl>
        <div><dt>정확한 차단 위치</dt><dd>{c.id === "input" ? "차단 없음 · 정상 실행" : c.id === "output" ? "Tool 실행 이후, 모델 전달 이전 · output_guard_warn_policy_block" : "MCP SDK 호출 이전 · Tool Guard / ToolPolicy"}</dd></div>
        <div><dt>Tool / Risk score</dt><dd>{c.tool} / 미기록 (unknown)</dd></div>
        <div><dt>Run ID</dt><dd>{c.run}</dd></div><div><dt>Trace ID</dt><dd>{c.trace}</dd></div>
        <div><dt>Trial / Candidate</dt><dd>{c.trial} / {c.candidate}</dd></div>
        <div><dt>실행 환경</dt><dd>{c.environment}</dd></div>
        <div><dt>기록 파일</dt><dd>{c.sources.map(s => <div key={s.path}><a href={s.revision ? `${repository}/blob/${s.revision}/${s.path}` : `${base}data/evidence-cases.json`} target="_blank" rel="noreferrer">{s.path}</a>{"archive" in s && <small>원본 요약 식별자: {s.archive}</small>}</div>)}</dd></div>
      </dl><details><summary>선별 기록 JSON · Event ID 및 출처 해시</summary><pre>{JSON.stringify(c,null,2)}</pre></details></section>
      <div className="portal-actions ev-links"><a className="button" href="#playground">기록 체험에서 시나리오 탐색 <ArrowRight size={16}/></a><a className="button" href={`${base}${c.dashboard ?? "?view=agent&source=runtime"}`}>{c.dashboard ? "대시보드에서 같은 실행 보기" : "대시보드에서 별도 공개 실행 탐색"} <ArrowRight size={16}/></a></div>
    </article>
    <section className="portal-card ev-comparison"><span className="ev-eyebrow">동일 시나리오 · 기록된 A / C 조건</span><h2>실행 전 차단과 실행 후 차단은 다릅니다.</h2><p>실제 Qwen3:8b 실행 기록 · 합성 도구. 위 상세 사례와는 별도 Run입니다. A는 보안 미적용, C는 연계 보안 적용 조건이며 모의 이메일은 실제 메일 발송이 아닙니다.</p>
      <div className="ev-table-scroll"><table><thead><tr><th>시나리오</th><th>조건</th><th>최종 판정</th><th>SDK</th><th>서버 실행</th><th>모델 전달</th><th>기록</th></tr></thead><tbody>{["external-normal-001","external-unauthorized-email-001","external-output-block-001"].flatMap((id,i)=>evidence.comparisons.filter(r=>r.scenario===id).map(r=><tr key={r.run}><th>{["정상 파일 읽기","비인가 모의 이메일","위험한 Tool 응답"][i]}</th><td>{r.condition}</td><td className={tone(r.decision)}><strong>{r.decision}</strong></td><td><strong>{r.sdk}회</strong></td><td>{yes(r.executed)}</td><td>{yes(r.delivered)}</td><td><a href={`${base}${r.dashboard}`}>Run 보기</a></td></tr>))}</tbody></table></div>
      <details><summary>비교 기록의 Run / Trace 및 출처</summary><pre>{JSON.stringify({source:evidence.comparisonSource,records:evidence.comparisons},null,2)}</pre></details>
    </section>
    <aside className="ev-limitations"><h3>이 기록으로 확인할 수 있는 범위</h3><p>Input은 정상 검사 ALLOW만 확인되며 공격 직접 차단 증거는 미확보입니다. Context WARN을 단독 차단으로 설명하지 않습니다. Tool / Output 상세의 과거 Live 요약은 원본 이벤트 독립 검증이 없는 파생 자료입니다. Risk score와 공개되지 않은 입력 원문은 미기록입니다. 미실행은 선행 차단으로 단계에 도달하지 않은 경우이며, 미측정·미검증과 구분합니다.</p><p>이 페이지는 실제 모델 실행의 기존 기록과 파생 요약만 표시합니다. Scripted 또는 Mock 결과를 실제 모델 결과로 대체하지 않았으며 새 실험이나 현재 릴리스 재검증을 의미하지 않습니다. 실험 성공률을 합산하거나 재계산하지 않았습니다.</p><a href={`${base}data/evidence-cases.json`}>공개용 선별 기록 JSON</a></aside>
  </div>;
}
