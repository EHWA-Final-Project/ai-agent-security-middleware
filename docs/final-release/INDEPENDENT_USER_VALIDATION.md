# 독립 사용자 수용 검증

상태: **PENDING_EXTERNAL_ACCEPTANCE**. Codex 자동화는 제3자 사용자 테스트가 아니다. 프로젝트에 참여하지 않은 사람이 아래 과정을 직접 수행하고 결과를 PM에게 전달해야 한다.

기록 머리말: 검증일 / 검증자(공개 동의 범위만) / OS / Python / Ollama / 모델 digest / ollmcp / 통합 commit / 설치 소요시간 / 사용한 문서 버전.

| 단계 | 수행·관측 | 상태 및 오류 기록 |
|---|---|---|
| 1 | 사전 지식 없이 Quick Start 읽기 | PENDING |
| 2 | 소스 확보 및 SHA 확인 | PENDING |
| 3 | 깨끗한 Python/의존성 설치 | PENDING |
| 4 | Ollama·Qwen3:8b 확인 | PENDING |
| 5 | Playground 직접 실행 | PENDING |
| 6 | 정상·공격·custom 합성 입력 | PENDING |
| 7 | ALLOW/WARN/BLOCK 해석 | PENDING |
| 8 | SDK/서버 실행과 출력 전달 구분 | PENDING |
| 9 | Proxy JSON/YAML 설정 | PENDING |
| 10 | ollmcp 0.35.1 정상 요청 | PENDING |
| 11 | 비인가 Tool 차단·위험 출력 보류 | PENDING |
| 12 | Evidence run_id 조회 | PENDING |
| 13 | 오류·문서 불편·종료 상태 보고 | PENDING |

각 단계에 명령, 기대 결과, 실제 결과, run_id, 익명화한 캡처 위치, PASS/FAIL/BLOCKED를 남긴다. 개인 문서·실제 이메일을 사용하지 않는다. 실패 기록도 보존한다. 보안 정책을 약화시키지 않는다. 다른 OS 검증은 수행한 경우에만 기록한다. 최종 의견은 ACCEPT / CHANGES_REQUIRED / BLOCKED 중 하나와 사유를 적는다.
