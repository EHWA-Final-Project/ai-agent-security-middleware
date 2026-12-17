const base = import.meta.env.BASE_URL;

// Narrated URLs stay absent until the approved voice has been rendered and checked.
export const films: { title: string; description: string; url: string | null; duration: string }[] = [
  { title: "전체 영상 · 자막", description: "아키텍처, 연결 방법, 실행 통제와 Evidence를 차례로 설명합니다.", url: `${base}media/GuardOn_Full.mp4`, duration: "7분 02초" },
  { title: "전체 영상 · 음성 해설", description: "한국어 내레이션과 자막으로 보는 전체 설명 영상입니다.", url: null, duration: "음성 제작 중" },
  { title: "발표용 영상 · 자막", description: "정상 실행, 실행 전 차단, 출력 전달 통제를 중심으로 살펴봅니다.", url: `${base}media/GuardOn_Short.mp4`, duration: "2분 46초" },
  { title: "발표용 영상 · 음성 해설", description: "한국어 내레이션과 함께 보는 발표용 핵심 시연입니다.", url: null, duration: "음성 제작 중" },
];
