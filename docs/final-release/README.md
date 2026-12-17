> **엔진 통합·QA 종료 당시 기록** — 아래 승인 대기 표현과 테스트 결과는 당시 기준입니다. 이후 Presentation Freeze 승인, 포털 공개와 main 통합이 완료됐습니다. 현재 안내는 [프로젝트 README](../../README.md), 문서 구분은 [문서 목차](../README.md)를 확인하세요. Strict Final Release NO-GO는 유지합니다.

# GuardOn 최종 개발·QA 인수인계

**개발·QA 종료. Presentation Freeze: 승인 가능한 후보. Strict Final Release: NO-GO.** 최종 코드 `cc1e60f6ccdcdd5e4c5155ffe634a1aac8230a5c`의 단일 전체 실행은 **1938 passed/59 skipped/실패·오류0**다. 이전 SHA 결과와 합산하지 않는다.

다음 사이트·체험·영상·QR·PPT 제작은 **[PRESENTATION_FREEZE.md](PRESENTATION_FREEZE.md)**에서 시작한다. 최신 문서 포함 commit은 PR57 HEAD다. 병합·태그 생성은 승인 전 수행하지 않았다.

| 문서 | 용도 |
|---|---|
| [최종 결정](FINAL_RELEASE_DECISION.md) | 두 Freeze 기준, 책임자 승인 범위 |
| [통합 보고](FINAL_INTEGRATION_REPORT.md) | 수정·보존 범위 |
| [QA](FINAL_QA_REPORT.md) / [Manifest](RELEASE_MANIFEST.json) | 단일 실행 SHA와 skip, 역사적 결과 |
| [Cross-platform QA](CROSS_PLATFORM_QA.md) | 지원 별도 macOS 증거·공식 수정 |
| [수용 체크리스트](RELEASE_ACCEPTANCE_CHECKLIST.md) | 종료 기준 |
| [고객 시작](CUSTOMER_QUICK_START.md) / [시연 실행표](FINAL_DEMO_QUICK_START.md) | Windows 실행·Proxy 설정·대표 입력 |
| [구조](FINAL_ARCHITECTURE.md) | 구성요소 위치·보호 경계 |
| [실험 근거](EXPERIMENT_EVIDENCE_MATRIX.md) / [발표 인계](PRESENTATION_HANDOFF.md) | 수치·분모·화면·그래프 |
| [교수 피드백](PROFESSOR_FEEDBACK_MATRIX.md) / [주장·한계](CLAIMS_AND_LIMITATIONS.md) | 검증된 범위와 미검증 구분 |
| [영상 계획](DEMO_AND_VIDEO_PLAN.md) | Recorded/Live 구분·촬영 순서 |
| [내부 사용자 수용](INTERNAL_USER_ACCEPTANCE_REPORT.md) / [외부 검증 이력](INDEPENDENT_USER_VALIDATION.md) | 미수행·BLOCKED 공개 |
| [스크립트 checksum](REPRODUCTION_SCRIPT_CHECKSUMS.md) | 소스4개 변경과 원자료 보존 |
| [macOS 재검증](MACOS_REVALIDATION.md) / [Windows QA 스크립트](run-final-qa.ps1) | 향후 재개용, 이번 작업에서 반복 실행하지 않음 |

비공개 DB·모델 원문·개인 경로·API key는 공개 Git에 포함하지 않는다. 모델 재실행/다운로드와 추가 외부 Benchmark·QA branch 생성은 중단했다. Native macOS 수정본, 최신 코드 관리자 Windows 전제조건, Live 고객 동선, 사용자 사용성은 미검증 한계로 남긴다.
