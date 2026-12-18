const base = import.meta.env.BASE_URL;

// Final delivery: captions and visual emphasis, without narration.
export const films: { title: string; description: string; url: string; duration: string }[] = [
  { title: "전체 서비스 시연 · 한국어 자막", description: "실제 사이트를 조작하며 설치·MCP 연결, 정책 설정, Recorded 체험과 Guard별 Evidence, 연구 결과를 안내합니다.", url: `${base}media/GuardOn_Full.mp4`, duration: "5분 51초" },
  { title: "발표용 핵심 시연 · 한국어 자막", description: "고객 연결 방법과 세 가지 실행 사례, Context 탐지·Tool 차단·출력 전달 차단의 근거를 짧게 보여줍니다.", url: `${base}media/GuardOn_Short.mp4`, duration: "2분 53초" },
];
