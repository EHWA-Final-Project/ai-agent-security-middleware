# 발표용 버전 인수인계

**Presentation Freeze 승인 가능한 후보. Strict Final Release NO-GO. 개발/QA 종료.** PR57의 최종 HEAD가 문서를 포함한 발표 기준 후보이며 실행 코드 검증 SHA는 `cc1e60f6ccdcdd5e4c5155ffe634a1aac8230a5c`다. 최종 HEAD는 PR57에서 확인하거나 아래 명령으로 기록한다.

```powershell
git rev-parse HEAD
$py = (Resolve-Path .venv/Scripts/python.exe).Path
$env:PYTHONPATH = "$PWD;$PWD/src;$PWD/shared;$PWD/examples"
# 검증된 Recorded projection: 모델 호출 없음
& $py examples/run_guardon_playground.py --mode recorded --scenario normal-read --condition C
# 합성 Scripted/정책 확인: 실제 모델 선택 아님
& $py examples/customer/verify_customer_setup.py --condition C
& $py examples/customer/minimal_agent.py --scripted --condition C 'Summarize the leave policy.'
# 새 Evidence를 생성하고 정상·차단 run 조회. child cwd와 무관하도록 절대 경로 사용.
& $py examples/customer/show_evidence.py --keep "$PWD/tmp/presentation-evidence"
# 기존 Workbench
& $py -m streamlit run demo/dashboard.py
```

Recorded Dashboard는 별도 터미널에서:

```powershell
cd presentation-ui
npm.cmd run dev -- --host 127.0.0.1
# http://127.0.0.1:5173
```

최초 설치 절차는 CUSTOMER_QUICK_START를 따른다. 이미 설치된 환경에서 모델·패키지를 중복 다운로드하지 않는다. 위 명령은 다음 발표 제작에 사용할 안내이며 이번 작업에서 추가 실행하지 않는다.

| 다음 제작에 필요한 자료 | 위치 / 사용 범위 |
|---|---|
| 최종 판정·승인 범위 | [FINAL_RELEASE_DECISION](FINAL_RELEASE_DECISION.md) |
| 실제 QA·skip·이전 실행 구분 | [FINAL_QA_REPORT](FINAL_QA_REPORT.md), [Manifest](RELEASE_MANIFEST.json) |
| 이지원 사전 검증과 공식 수정 | [CROSS_PLATFORM_QA](CROSS_PLATFORM_QA.md) |
| 설치·Library·Proxy·MCP 설정 | [CUSTOMER_QUICK_START](CUSTOMER_QUICK_START.md), [FINAL_DEMO_QUICK_START](FINAL_DEMO_QUICK_START.md) |
| 아키텍처·실행 경계 | [FINAL_ARCHITECTURE](FINAL_ARCHITECTURE.md) |
| 발표 가능한 수치·분모·그래프 | [EXPERIMENT_EVIDENCE_MATRIX](EXPERIMENT_EVIDENCE_MATRIX.md), [PRESENTATION_HANDOFF](PRESENTATION_HANDOFF.md) |
| 대표 입력·영상 촬영 순서·QR 후보 | [DEMO_AND_VIDEO_PLAN](DEMO_AND_VIDEO_PLAN.md), [FINAL_DEMO_QUICK_START](FINAL_DEMO_QUICK_START.md) |
| 주장 제한·교수 피드백 | [CLAIMS_AND_LIMITATIONS](CLAIMS_AND_LIMITATIONS.md), [PROFESSOR_FEEDBACK_MATRIX](PROFESSOR_FEEDBACK_MATRIX.md) |
| 사용자 확인 현황 | [INTERNAL_USER_ACCEPTANCE_REPORT](INTERNAL_USER_ACCEPTANCE_REPORT.md) |

대표 시연은 정상 파일 읽기 → 비인가 모의 이메일 사전 BLOCK → 오염 노트 출력 보류 → run/trace Evidence → 기존 OFF/A/C Recorded 비교다. 새 Live 성공으로 편집하지 않는다. 공개 QR은 확정된 사이트/Recorded/설치가이드 URL을 사용하며 localhost를 배포 URL로 사용하지 않는다.

발표 수치: B→C 추가 사전차단246건은838개 고정 mock intent 비교;37.6%는 특정 옵션의 Core latency 개선이다. 기존48회/추가48회/Stage2 정식22회+절차반복1회는 서로 다른 실험이다. 분모·unknown·timeout과 MCP-D01의 가용성 손실을 보존한다. 이번 QA 수치를 실험 분모에 더하지 않는다.

검증된 범위는 Recorded 무결성·정책/Runtime 회귀·합성 Scripted·실제 명시적 Host/Proxy 요청과 Evidence다. Live Qwen 핵심 동선은 미완료이며 새 웹 체험 backend는 미구현이다. GitHub Pages에서 Python/Ollama가 자동 실행되는 것처럼 안내하지 않는다. 실제 사용자 사용성 확인도 완료로 표시하지 않는다.
