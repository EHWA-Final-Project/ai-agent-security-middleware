import { useEffect, useRef, useState } from "react";
import { ArrowRight, CaretDown } from "@phosphor-icons/react";
import "./navigation.css";

const base = import.meta.env.BASE_URL;
const panels: Record<string, { description: string; links: { label: string; description: string; href: string }[] }> = {
  architecture: { description: "GuardOn이 요청을 검사하고 도구 실행을 통제하는 구조를 살펴보세요.", links: [
    { label: "4단계 Guard와 연결 구조", description: "Input · Context · Tool · Output", href: "#architecture" },
    { label: "실제 검증 근거", description: "구조가 실행에 반영된 사례 확인", href: "#evidence" },
  ] },
  playground: { description: "시나리오와 조건을 직접 선택해 과거 실행 결과를 비교합니다. 새 AI 실행은 없습니다.", links: [
    { label: "시나리오 선택·재생", description: "정상 읽기 · 모의 이메일 · 위험한 출력", href: "#playground" },
    { label: "차단 근거 확인", description: "Guard 판정과 출처를 정리한 대표 사례", href: "#evidence" },
    { label: "전체 실험 기록", description: "대시보드에서 개별 실행 조사", href: `${base}?view=agent` },
  ] },
  evidence: { description: "무엇을 탐지했고 어디서 막았는지, 판정과 실제 실행을 구분해 확인합니다.", links: [
    { label: "Guard별 대표 사례", description: "Rule · SDK 호출 · 실행 · 출력 전달", href: "#evidence" },
    { label: "조건을 바꾸며 비교하기", description: "기록 체험에서 시나리오 직접 선택", href: "#playground" },
    { label: "공개 근거 JSON", description: "Run ID · Trace ID · 출처 기록", href: `${base}data/evidence-cases.json` },
  ] },
  connect: { description: "웹 기록 체험을 넘어, 내 PC에 GuardOn을 설치하고 연결하는 방법입니다.", links: [
    { label: "Python Library 연결", description: "Agent 코드에 GuardOn 연결", href: "#python" },
    { label: "MCP Proxy·Host 설정", description: "설치부터 정책과 안전한 종료까지", href: "#connect" },
    { label: "개발자 설명서 PDF", description: "설정과 실행 방법을 문서로 보기", href: `${base}guides/GuardOn_Integration_Guide.pdf` },
  ] },
  evaluation: { description: "실험 조건과 공개 수치를 확인하고, 결과가 의미하는 범위를 살펴보세요.", links: [
    { label: "연구 결과와 평가 조건", description: "벤치마크 · Agent Host · 검증 한계", href: "#evaluation" },
    { label: "실험 조건 비교", description: "대시보드에서 비교 그래프 확인", href: `${base}?view=comparison` },
  ] },
  resources: { description: "발표용 시연 영상과 사용자·개발자 설명서를 한곳에서 확인하세요.", links: [
    { label: "시연 영상 보기", description: "짧은 발표용 영상과 전체 설명 영상", href: "#resources" },
    { label: "사용자 설명서 PDF", description: "처음 사용하는 분을 위한 시작 안내", href: `${base}guides/GuardOn_Visitor_Quick_Start.pdf` },
    { label: "개발자 설명서 PDF", description: "Python·MCP 설치 및 연결", href: `${base}guides/GuardOn_Integration_Guide.pdf` },
  ] },
};

export default function PortalNavigation({ pages, page, mobileOpen, onNavigate }: {
  pages: { id: string; label: string }[]; page: string; mobileOpen: boolean; onNavigate: () => void;
}) {
  const [open, setOpen] = useState<string | null>(null);
  const nav = useRef<HTMLElement>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const cancelClose = () => { if (timer.current) clearTimeout(timer.current); };
  useEffect(() => { setOpen(null); }, [page, mobileOpen]);
  useEffect(() => {
    const outside = (e: PointerEvent) => { if (!nav.current?.contains(e.target as Node)) setOpen(null); };
    document.addEventListener("pointerdown", outside);
    return () => { document.removeEventListener("pointerdown", outside); if (timer.current) clearTimeout(timer.current); };
  }, []);
  return <nav ref={nav} id="portal-navigation" aria-label="포털 메뉴" className={mobileOpen ? "is-open" : ""}
    onPointerEnter={cancelClose}
    onPointerLeave={e => { if (e.pointerType === "mouse") { cancelClose(); timer.current = setTimeout(() => setOpen(null), 160); } }}
    onBlur={e => { if (!e.currentTarget.contains(e.relatedTarget)) setOpen(null); }}
    onKeyDown={e => { if (e.key === "Escape" && open) { e.preventDefault(); nav.current?.querySelector<HTMLButtonElement>(`#nav-trigger-${open}`)?.focus(); setOpen(null); } }}>
    {pages.map(p => {
      const panel = panels[p.id];
      const current = page === p.id || (page === "python" && p.id === "connect");
      if (!panel) return <a key={p.id} className="nav-home" href={`#${p.id}`} aria-current={current ? "page" : undefined} onPointerEnter={() => { cancelClose(); setOpen(null); }} onClick={() => { setOpen(null); onNavigate(); }}>{p.label}</a>;
      return <div className="nav-disclosure" key={p.id}
        onPointerEnter={e => { if (e.pointerType === "mouse" && matchMedia("(hover: hover)").matches) { cancelClose(); setOpen(p.id); } }}>
        <a className="nav-page-link" id={`nav-page-${p.id}`} href={`#${p.id}`} aria-current={current ? "page" : undefined}
          onClick={() => { cancelClose(); setOpen(null); onNavigate(); }}>{p.label}</a>
        <button className="nav-trigger" id={`nav-trigger-${p.id}`} aria-label={`${p.label} 하위 메뉴`} aria-expanded={open === p.id} aria-controls={`nav-panel-${p.id}`}
          onClick={() => { cancelClose(); setOpen(open === p.id ? null : p.id); }}
          onKeyDown={e => { if (e.key === "ArrowDown") { e.preventDefault(); setOpen(p.id); requestAnimationFrame(() => nav.current?.querySelector<HTMLAnchorElement>(`#nav-panel-${p.id} a`)?.focus()); } }}>
          <CaretDown size={12} aria-hidden="true"/>
        </button>
        <div className="nav-panel" id={`nav-panel-${p.id}`} aria-labelledby={`nav-page-${p.id}`} hidden={open !== p.id}>
          <div className="nav-panel-intro"><span>GuardOn · {p.label}</span><p>{panel.description}</p></div>
          <div className="nav-panel-links">{panel.links.map(link => <a href={link.href} key={link.href} onClick={() => { setOpen(null); onNavigate(); }}><span><strong>{link.label}</strong><small>{link.description}</small></span><ArrowRight size={18} aria-hidden="true"/></a>)}</div>
        </div>
      </div>;
    })}
  </nav>;
}
