# 교수님 피드백 대응 매트릭스

출처: 사용자 요청의 이전 7항목, 첨부 교수님_피드백.pdf 3쪽 및 12/4 요약 13항목. VERIFIED는 명시한 범위만 뜻하며 외부 사용자 ACCEPT를 의미하지 않는다. 역사적 수치의 분모·SHA는 EXPERIMENT_EVIDENCE_MATRIX, 이번 실행 결과는 FINAL_QA_REPORT에 연결한다.

| ID / 요구 요지 | 기존 문제 → 보완 | PR / 코드·문서 | 테스트·평가 근거 | 상태 / 남은 한계 |
|---|---|---|---|---|
| 이전1 공격 대상 명확화 | 공격 정의 모호 → PI/실행 경계 중심 | #26/#27, ../THREAT_MODEL.md | 공격 ID/표면/목표 표 | COMPLETE (문서 검수); 범용 공격 탐지 아님 |
| 이전2 PI/Jailbreak 구체화 | 연구 목표 혼합 → 주범위·탐색적 범위 분리 | #26/#27, CLAIMS_AND_LIMITATIONS | PAIR 10건 Input0/10 보존 | PARTIAL; 다중턴·포괄 Jailbreak OUT_OF_SCOPE |
| 이전3 자체 시나리오 편중 | 합성 중심 → 외부 출처·변환 명세 | #27/#54, benchmarks/ | Holdout1294, 추가12표본 | PARTIAL; 공개 원본 재실행/대표성 제한 |
| 이전4 정상·공격 Benchmark | 객관적 분모 부족 → 정상/공격 분리 | #27/#54, src/evaluation/ | 838공격/456정상; 추가6쌍 | PARTIAL; unknown·권리 미확인 유지 |
| 이전5 Threshold 2개 비교 | 구조 정당화 약함 → 8점 sweep | #27, ../CONTEST_EVALUATION_SUMMARY.md | 0.70~0.98; C 원인별 표 | COMPLETE (문서 검수); 기존 원본 검수 보고, 이번 raw 재실행 아님 |
| 이전6 B/C 차이 입증 | 독립·연계 효과 혼동 → 동일 intent 비교 | #26/#27/#42, src/security/orchestrator/ | Mock pre71/838→317/838; SDK1→0 고정 재현 | PARTIAL; 실제 LLM 일반 ASR 아님, 원본 비교 DB 미수신 |
| 이전7 Threshold/Latency | 지연·민감도 부족 → Core/E2E 분리 | #44/#47/#53, src/security/policy/conditions.py | D37.6% 특정옵션, default 이득없음 | COMPLETE (문서 검수); 전체 Agent 속도 아님 |
| 12/4-1 설치 위치 | 고객 진입점 불명 → 저장소 설치/로컬 프로세스 | #55, examples/customer/ | customer setup6개 통과; Quick Start | PARTIAL; 내부 clean 설치 PASS; 핵심 Live·사용자 확인 미완료 |
| 12/4-2 기존 Agent 연결 | 연결 방법 없음 → Library/Proxy 두 방식 | #55, minimal_agent.py / proxy_server.py | 라이브러리 회귀+추가3테스트; Live timeout | PARTIAL; 최종 생성 답변 미검사 |
| 12/4-3 구성요소 위치 | Agent/Client/Server 혼동 → 프로세스·stdio 도식 | #53/#55, FINAL_ARCHITECTURE | 소스 경로·sequence diagram | COMPLETE (문서 검수); 원격 transport 미구현 |
| 12/4-4 파일·이메일 설정 | 허용범위 불명 → YAML 두 allowlist/경로/수신자 | #55, gateway.customer.yaml / gateway_config.py | A/B/C/D customer setup 실제 서버 | COMPLETE (합성 구현 검증); 실메일 발송 없음 |
| 12/4-5 테스트·고객 환경 구분 | 데모를 운영처럼 표현 → 차이표 | #55, CUSTOMER_QUICK_START | 합성 files/notes만 검증 | COMPLETE (문서 검수); 임의 고객 서버 미검증 |
| 12/4-6 전체 호출 흐름 | 판정·실행·전달 혼동 → 경계별 관측 | #53/#54, gateway.py / agent_gateway_bridge.py | Runtime/Gateway 회귀; 추가48 저장 관측 | PARTIAL; 강화 ACL 통합 tests 환경 제한 |
| 12/4-7 MCP-D01 의미 | 오염 설명·판정 혼동 → 사전 격리/중립화 | #53/#56, description_check.py | S04 C 원래 과제0/2·대체검색2/2 | PARTIAL; 가용성 손실 포함, 키워드 우회 가능 |
| 12/4-8 ALLOW/WARN/BLOCK | 판정과 실행을 동일시 → 독립 필드 설명 | #53/#54, runtime/runner.py / gateway_attribution.py | pre/post·SDK·forwarding tests | COMPLETE (문서 검수); unknown 보존 |
| 12/4-9 추가 Agent 연동 | 자체 Agent 한정 → ollmcp0.35.1 | #56, additional-agent-evaluation-20261207 | 원본 정식22+반복1, CLI 설치 확인 | PARTIAL; 이번 RC 전체 Live 재실행 미완료 |
| 12/4-10 적용 전후 효과 | 비교 없음 → Direct OFF/A/C | #56, evaluation_metrics.csv/json | 정상2/2, 비인가 OFF2/2→C0/2 | COMPLETE (집계 산술만); 새 인과·일반화 주장 불가 |
| 12/4-11 기술 차별성 | MCP 연동만 강조 → 연계·정책·Evidence | #26/#42/#53/#56, FINAL_ARCHITECTURE | B/C 고정요청과 OFF/A/C 구분 | COMPLETE (문서 검수); 기반 모델 성능 개선 아님 |
| 12/4-12 오류·Evidence | 원인 추적 불명 → run/trace·lifecycle·거부 범위 | #53/#55, gateway.py / show_evidence.py | timeout/cancel/error 회귀; Evidence tests | PARTIAL; 초기 연결/미등록 Proxy 호출별 DB 보장 없음 |
| 12/4-13 기존 화면·외부평가 유지 | 변경 위험 → 원자료/Recorded 유지 | #54/#56, presentation-ui/ | dev 대비 UI·기존48자료 무변경; UI13 tests+build PASS | COMPLETE (보존·UI 회귀) |

모든 항목을 완료로 일괄 처리하지 않는다. 구현·문서·집계 검수·새 실행·독립 사용자 검증은 별도 상태다. 정확한 최종 회귀 수치는 QA 보고서의 한 실행을 사용하며 팀원 과거 수치와 합산하지 않는다.

후속 근거: FINAL_QA_REPORT의 final-check 기록, INTERNAL_USER_ACCEPTANCE_REPORT의19단계, FINAL_DEMO_QUICK_START의장면 표. COMPLETE는 해당 문서·집계·구현 범위만 뜻한다. 12/4-4·8·12는 새 Host7호출과6개 run/trace 및 서버 counter로 보강했다. 12/4-9는 Host 전송 확인, 실제 모델 OFF/A/C는 NOT VERIFIED다. 12/4-6의 강화 ACL/lifecycle 역시 NOT VERIFIED이며 기존 PARTIAL을 유지한다.

최신 전체 회귀 업데이트: `8dbceacad661dbf463c0f762a3a50e66d0482ac6`에서1975 passed/5 skipped/실패0. 기존 ACL·symlink 차단 및 강화 Gateway lifecycle 회귀 미검증은 해소됐다. 피드백12/4-6·12의 해당 자동 회귀 근거는 확인 완료이며 실제 모델 Live·사용자 수용은 계속 PARTIAL이다. FINAL_QA_REPORT 최신 결과 참조.


후속 cross-platform 근거: [Internal Cross-platform Pre-integration QA](CROSS_PLATFORM_QA.md). 지원의 별도 macOS SHA 결과와 공식 수정 SHA의 QA는 연구 실험/사용자 수용 완료와 구분한다. Recorded LF/CRLF 검증 및 취소 cleanup을 수정했으나 macOS 공식 수정본 Live는 NOT VERIFIED다. 기존 연구 수치·분모·그래프는 유지한다.
