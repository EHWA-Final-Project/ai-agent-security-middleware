const base = import.meta.env.BASE_URL;

// Final delivery: captions and visual emphasis, without narration.
export const films: { title: string; description: string; url: string; duration: string }[] = [
  { title: "전체 영상 · 자막", description: "아키텍처, 연결 방법, 실행 통제와 Evidence를 차례로 설명합니다.", url: `${base}media/GuardOn_Full.mp4`, duration: "7분 02초" },
  { title: "발표용 영상 · 자막", description: "정상 실행, 실행 전 차단, 출력 전달 통제를 중심으로 살펴봅니다.", url: `${base}media/GuardOn_Short.mp4`, duration: "2분 46초" },
];
