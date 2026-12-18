# GuardOn 최종 서비스 시연 영상

최신 공개 포털을 Chrome에서 직접 클릭·스크롤·조건 변경하여 녹화했습니다. 공통 장면을 재사용한 두 편집본이며 한국어 자막을 영상에 포함했습니다. 각 줄의 글자 뒤에만 불투명 검정 박스를 두고 흰색 글씨로 표시합니다. 전체 폭의 검정 띠와 작은 장 제목은 제거했습니다. 음성은 없습니다.

녹화 기준 dev: `2547f1b3fc27f8b9d6af46dcde2d55348fac8fbb`

## 전체 서비스 영상

- 파일: GuardOn_Full_Demo_KR.mp4
- 길이: 05:51
- 1920×1080 · 30fps · H.264/yuv420p · MP4 faststart
- 공개 주소: https://ehwa-final-project.github.io/ai-agent-security-middleware/media/GuardOn_Full.mp4

| 시작 | 장면 |
|---|---|
| 00:00 | 서비스 소개 |
| 00:14 | 보안 구조 |
| 00:31 | Guard Plugin |
| 00:44 | 검사와 실행 통제 |
| 00:55 | 설치 가이드 |
| 01:10 | Python Library |
| 01:26 | MCP Proxy |
| 01:41 | MCP Host 설정 |
| 01:56 | 사용자 맞춤형 정책 |
| 02:16 | 공개 코드와 재현 문서 |
| 02:26 | 기록 체험 · 정상 요청 |
| 02:40 | 기록 체험 · 실행 전 차단 |
| 02:55 | 기록 체험 · 출력 전달 차단 |
| 03:10 | Recorded Replay |
| 03:20 | Input 검사 근거 |
| 03:32 | Context 탐지 → 실행 전 차단 |
| 03:50 | Tool Guard 근거 |
| 04:02 | Output WARN → 정책 BLOCK |
| 04:17 | Rule · Run · Trace |
| 04:31 | GuardOn 적용 전후 |
| 04:43 | 연구 결과와 외부 데이터 |
| 04:58 | Threshold 민감도 |
| 05:11 | Adaptive 처리 비용 |
| 05:24 | 실제 Agent·MCP 검증 |
| 05:39 | 직접 확인하기 |

## 발표용 핵심 영상

- 파일: GuardOn_Presentation_Demo_KR.mp4
- 길이: 02:53
- 1920×1080 · 30fps · H.264/yuv420p · MP4 faststart
- 공개 주소: https://ehwa-final-project.github.io/ai-agent-security-middleware/media/GuardOn_Short.mp4

| 시작 | 장면 |
|---|---|
| 00:00 | 서비스 소개 |
| 00:12 | 설치 가이드 |
| 00:20 | Python Library |
| 00:28 | MCP Proxy |
| 00:35 | MCP Host 설정 |
| 00:42 | 사용자 맞춤형 정책 |
| 00:52 | 보안 구조 |
| 01:02 | Guard Plugin |
| 01:07 | 기록 체험 · 정상 요청 |
| 01:19 | 기록 체험 · 실행 전 차단 |
| 01:33 | 기록 체험 · 출력 전달 차단 |
| 01:47 | Context 탐지 → 실행 전 차단 |
| 02:01 | Output WARN → 정책 BLOCK |
| 02:09 | Rule · Run · Trace |
| 02:17 | GuardOn 적용 전후 |
| 02:25 | 연구 결과와 외부 데이터 |
| 02:33 | 실제 Agent·MCP 검증 |
| 02:43 | 직접 확인하기 |

## 출처와 해석

- 화면: 공개 포털 home / architecture / connect / python / playground / evidence / evaluation / resources, 공개 GitHub, Recorded Dashboard comparison / benchmark.
- 수치: docs/final-release/EXPERIMENT_EVIDENCE_MATRIX.md와 공개 Evidence·실행 기록. 새로운 모델 실행·평가는 하지 않았습니다.
- Recorded 웹 탐색, Scripted 검증, 과거 실제 모델 실행, Mock/Core-only 평가를 구분합니다.
- Context WARN은 단독 차단이 아닙니다. Tool Guard·정책 BLOCK 및 SDK 0회를 함께 확인합니다. Output WARN 이후 정책 BLOCK은 이미 실행된 Tool의 결과 전달을 막습니다.
- Input은 공개 실제 모델 기록에서 정상 ALLOW를 확인했습니다. 공격 직접 차단의 실제 모델 근거는 확보하지 못했으며 Scripted 결과로 대체하지 않았습니다.
- Tool/Output 상세 중 과거 Live 요약에서 파생된 기록을 현재 버전의 신규 실행이나 원본 이벤트 독립 검증으로 표현하지 않습니다.
- 공개 코드와 재현 문서를 안내하며 확인되지 않은 오픈소스 라이선스 사용 권한을 주장하지 않습니다.
- Presentation Freeze는 유지되며 Strict Final Release는 NO-GO입니다.

## 검증 및 연결

- Chrome 데스크톱과 모바일 에뮬레이션에서 두 영상의 시작·중간·끝 탐색 및 재생, 1920×1080 메타데이터를 확인했습니다. 실물 iOS/Safari 재생은 별도 미검증입니다.
- 주요 자막·Rule·정책·실행 횟수 장면을 추출하여 확인했습니다. SRT는 참고용이며 MP4 자체에 자막이 포함되어 있습니다.
- 기존 media/GuardOn_Full.mp4, GuardOn_Short.mp4, GuardOn_Captioned_Videos.zip 주소를 유지합니다. Home·Playground QR 목적지 및 설명서 URL을 변경하지 않았습니다.
- 이전 공개 영상과 ZIP은 로컬 제작 폴더에 백업했습니다. Git 이전 커밋에도 보존됩니다.
- 자료실: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#resources

## 파일 무결성

```json
[
  {
    "file": "GuardOn_Full_Demo_KR.mp4",
    "publicFile": "GuardOn_Full.mp4",
    "sha256": "45e32f16f8c28d5f3d9e87cf0f2156be64c3d079374d369241aa329db9dd5377",
    "bytes": 14707207,
    "duration": 350.934,
    "width": 1920,
    "height": 1080,
    "fps": "30/1",
    "codec": "h264"
  },
  {
    "file": "GuardOn_Presentation_Demo_KR.mp4",
    "publicFile": "GuardOn_Short.mp4",
    "sha256": "2dc3ffdfe246af68d75feb5fb5d0d3383f5674f16ed4ddf7ff441879eea8366a",
    "bytes": 9688076,
    "duration": 173,
    "width": 1920,
    "height": 1080,
    "fps": "30/1",
    "codec": "h264"
  }
]
```
