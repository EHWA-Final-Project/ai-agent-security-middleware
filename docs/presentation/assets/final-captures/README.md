# GuardOn 최종 PPT 캡처

최신 공개 포털 기준: dev 39e5273cad65ea7cb8ddf3a165ab8e1fe0e5a516 / PR #71.
캡처 시각: 2026-12-17T22:29:01.724Z

raw/는 강조 없는 실제 브라우저 캡처, highlighted/는 같은 화면에 얇은 테두리를 올린 버전, qr/는 두 직접 접속 QR입니다. 1920×1200 Desktop, deviceScaleFactor 2. 필요한 영역은 크롭했습니다. 09·10은 보관된 실제 로그 발췌를 브라우저에서 열람한 화면이며 공식 UI나 새 터미널 실행 화면이 아닙니다.

사이트/소스/연구 데이터는 변경하지 않았습니다. 코드 캡처에만 글자 확대와 긴 줄 자동 줄바꿈을 적용했습니다. 강조는 브라우저 캡처용 오버레이이며 공개 사이트에 반영되지 않습니다.

## 01_portal_home

- 출처: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#home
- 공개 Home · 비인가 모의 이메일 C. SDK 0, 실행/전달 아니오.
- PNG: 2560 × 1950

## 02_custom_tool_policy

- 출처: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#connect
- 공개 설치 가이드의 설정 예시. servers 노출 목록과 tool_policy 실행 허용 목록 구분. 코드 내용 유지, 캡처에서만 줄바꿈/글자 확대.
- PNG: 1858 × 1632

## 03_mcp_host_config

- 출처: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#connect
- 공개 Host 설정 템플릿. 사용자 경로 치환이 필요한 예시이며 실행 중인 프로세스 화면은 아님. 실제 연결 증거는 10번.
- PNG: 1858 × 1401

## 04_playground_overview

- 출처: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#playground
- Recorded 웹 체험 전체. 새 AI 추론 및 도구 실행 없음.
- PNG: 2560 × 2320

## 05_normal_allow

- 출처: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#playground
- 정상 파일 읽기 · 조건 C · 동일 viewport/영역/스타일. Recorded 표기와 run_id 유지.
- PNG: 2448 × 1305

## 06_pre_execution_block

- 출처: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#playground
- 비인가 모의 이메일 · 조건 C · 동일 viewport/영역/스타일. Recorded 표기와 run_id 유지.
- PNG: 2448 × 1305

## 07_post_execution_block

- 출처: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#playground
- 위험한 Tool 출력 · 조건 C · 동일 viewport/영역/스타일. Recorded 표기와 run_id 유지.
- PNG: 2448 × 1305

## 08_abcd_comparison

- 출처: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#playground
- 비인가 모의 이메일 A/C 강조. 실제 이메일 발송 아님. 조건별 출처 유지, D는 별도 cohort.
- PNG: 2448 × 1163

## 11_demo_resources

- 출처: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#resources
- 발표용 2분46초 / 전체 7분02초 자막 영상 및 PDF. 두 영상은 음성 없음.
- PNG: 2480 × 1300

## 09_evidence_detail

- 출처: 기존 로컬 기록 (아래 설명 참조)
- 실제 보관 Evidence 출력 로그의 동일 run 이벤트. SDK/출력 전달 필드는 unknown. 다른 실행의 0회 값을 합성하지 않음.
- PNG: 3528 × 1940

## 10_local_mcp_verification

- 출처: 기존 로컬 기록 (아래 설명 참조)
- 좌: Customer Setup 실제 실행 명령/5개 결과. 우: 실제 ollmcp 명시적 Host 호출. 같은 run으로 합산하지 않음; LLM 추론 없음.
- PNG: 3528 × 1861

## 12_qr_portal

- 출처: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#home
- PNG 픽셀을 jsQR로 재판독하여 정확한 URL 일치 확인. 실물 카메라 검증은 아님.
- PNG: 1600 × 1600

## 13_qr_playground

- 출처: https://ehwa-final-project.github.io/ai-agent-security-middleware/portal/#playground
- PNG 픽셀을 jsQR로 재판독하여 정확한 URL 일치 확인. 실물 카메라 검증은 아님.
- PNG: 1600 × 1600

## 사용 시 구분

- 공개 Playground는 Recorded/Replay입니다. 새로운 요청의 AI 추론 또는 원격 MCP 실행이 아닙니다.
- 정책 및 Host 설정은 공식 가이드 템플릿입니다. 실제 PC의 경로와 동일하다고 설명하지 마세요.
- 09의 누락 필드는 unknown으로 유지했습니다. 10의 다른 검증에서 얻은 SDK 0을 09 run에 덧붙이지 않았습니다.
- 10의 명령은 이미 수행된 Customer Setup 기록입니다. Host 기록은 명시적 호출이며 실제 LLM Pilot 성공을 의미하지 않습니다.
- QR은 생성 PNG를 디코더로 재판독했습니다. 스마트폰 카메라 실물 테스트는 수행하지 않았습니다.

## 09·10 로컬 출처 및 무결성

아래 경로는 제작 PC Desktop 기준입니다. 원문 로그를 변경하지 않았으며 선택한 이벤트/결과만 화면에 표시했습니다. Host 로그의 UTF-16LE 인코딩을 올바르게 해석했습니다.

- `GuardOn_Presentation_Assets/Text/dynamic-terminal-transcript.json`
  - SHA-256: `6d9af2f8da54e6a80dcff3d5fba4602be1310f68a4557379f1e3fa1bdf2acbae`
- `GuardOn_Presentation_Assets/Text/dynamic-terminal-output-1.txt`
  - SHA-256: `156b95b197ea55d9a7a41139dd572ec711cf90739e44c6f5427cd52d1f0b8b46`
- `GuardOn_Presentation_Assets/Text/dynamic-terminal-output-3.txt`
  - SHA-256: `72f95e6b3c488a3fee7feae8a1d112630260e57f6bb113a1a16caaf6c2851605`
- `guardon-release-private/final-check/host.log`
  - SHA-256: `7bccc47d74479da81f22281231aab53bc8a1d7d104d20f70cee9fee41398aa55`
- `guardon-release-private/final-check/ollmcp-transport/result.json`
  - SHA-256: `b265cef26c7b11d87b4fcc65d97d3dab04fd4a0424671ce67ed9bc618d1f0dbf`

## 캡처 점검

01~11 원본/강조 쌍 22장과 QR 2장, 총 24 PNG입니다. 원본/강조 쌍의 크기가 일치하며 05~07은 모두 2448×1305입니다. 읽기 쉬운 영역 크롭을 적용했습니다. 영상의 브라우저 재생기는 165.934초를 2:45로 절삭 표시할 수 있으나 사이트 제목의 2분46초는 반올림한 길이입니다. 영상은 수정하지 않았습니다.
