# GuardOn PPT용 이미지 모음

공개 배포된 최종 dev `b4b19a5ed681c54b9e013b7d8a894b040678cc21` 기준 자료입니다. 공식 사이트와 Dashboard는 공개 URL에서 새로 캡처했고 실제 MCP·Library·Evidence 실행 화면은 기존 실제 시연 녹화의 캡처를 재사용했습니다. 새 모델 실행이나 연구 평가를 수행하지 않았습니다.

## 폴더 구성과 PPT 추천

| 폴더 | 포함 자료 | 추천 용도 |
|---|---|---|
| `01_Site_Playground` | 공식 사이트, Recorded 체험, 출력 통제, 모바일 | 프로젝트 소개·웹 체험 안내 |
| `02_Dashboard_Evidence` | Dashboard 5개 화면, Recorded 상세, 실제 SQLite Evidence | 실험 결과·추적 가능성 |
| `03_Architecture` | 전체 구조, Library/Proxy 연결, 보안 처리 흐름, B/C/D 연계 | 시스템 설계·차별점 |
| `04_MCP_Execution` | MCP·Python 가이드, 실제 정상/차단 실행, Scripted Library, ToolPolicy | 고객 적용·실행 시연 |
| `05_QR` | 포털·체험판·Dashboard·GitHub·연결 가이드·전체 영상 | 마지막 슬라이드·포스터 |
| `06_Sources` | 캡처 출처, 이미지 크기, 실제 명령 출력·시각 | 발표 내용 근거 확인 |

일반 화면은 1920×1080 PNG입니다. 모바일 및 다이어그램은 내용에 맞춘 크기입니다. PPT에서는 비율을 고정하고 삽입하세요. QR은 PNG와 SVG를 모두 제공하며, 큰 인쇄물에는 SVG가 적합합니다. QR의 흰 여백을 자르지 마세요. 다이어그램 편집이 필요하면 `03_Architecture/Architecture_Source_Mermaid.md`의 원문을 사용하세요.

## 슬라이드에 바로 붙일 설명

- **공식 사이트:** “GuardOn의 구조·Recorded 체험·로컬 연결 방법과 실험 결과를 한곳에서 제공합니다.”
- **Playground:** “과거 실제 실행 기록을 탐색하며 조건별 SDK 호출, 실제 Tool 실행과 출력 전달을 구분합니다.”
- **Dashboard:** “기존 공개 평가의 조건별 결과와 개별 실행 근거를 조회합니다.”
- **Evidence:** “run_id·trace_id를 통해 Guard 판정, Tool 실행 여부와 출력 통제 근거를 추적합니다.”
- **아키텍처:** “Gateway와 Runtime이 다층 Guard 판정을 실제 실행 경계에 적용하고 Evidence를 보존합니다.”
- **MCP 시연:** “정상 요청은 실행하고, 허용하지 않은 Tool·경로는 SDK 호출 전에 차단합니다.”

## 실제 실행과 Recorded 구분

`02_Dashboard_Evidence/08_Actual_SQLite_Evidence.png`와 `04_MCP_Execution/03_Actual_MCP_Normal_and_Block.png`, `04_Actual_Scripted_Library.png`는 2026-12-18 한국 시간의 실제 로컬 실행 화면입니다. 촬영 전용 브라우저 터미널이 실제 PowerShell 프로세스의 입출력을 표시했으며 개인 경로는 가렸습니다. 관련 명령은 각각 exit 0이고 출력 원문을 `06_Sources`에 포함했습니다. Scripted Library는 실제 MCP Tool을 사용하지만 Qwen의 실시간 추론은 아닙니다.

그 외 Playground·Dashboard 화면은 Recorded 탐색입니다. 가이드·정책 설정 화면은 연결 안내이며 실행 성공의 증거와 구분하세요. 기존 연구 수치·분모를 변경하거나 서로 다른 실험과 합산하지 마세요.

Proxy는 로컬 stdio 연결이며 원본 사용자 프롬프트·전체 Agent Context를 자동으로 알지 못합니다. 출력 전달 차단은 이미 수행된 외부 실행의 롤백이 아닙니다. 실제 이메일 발송은 없으며 모의 Tool입니다. Presentation Freeze는 확정됐지만 Strict Final Release는 NO-GO이고 Qwen Live 검증의 한계가 남아 있습니다.

## QR 목적지

- `Portal`: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/
- `Playground`: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#playground
- `Dashboard`: https://ehwa-final-project.github.io/ai-agent-security-middleware/
- `Guide`: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#connect
- `Video`: https://ehwa-final-project.github.io/ai-agent-security-middleware/media/GuardOn_Full.mp4
- `GitHub`: https://github.com/EHWA-Final-Project/ai-agent-security-middleware

기존 검증된 QR을 바이트 변경 없이 재사용했습니다. `verified-links.json`은 기존 QR 생성 당시 판독 기록입니다. 새 사이트 캡처 시각·URL은 `06_Sources/capture-provenance.json`에서 확인할 수 있습니다. ZIP의 파일 무결성은 `SHA256SUMS.txt`에 기록했습니다.
