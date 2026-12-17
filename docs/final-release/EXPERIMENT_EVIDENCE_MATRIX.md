# Experiment / Claim-to-Evidence Matrix

이번 검수는 과거 실험을 재실행한 것이 아니다. 아래 수치는 원본 인계 JSON/CSV·PDF 또는 저장소 보고서와 대조한 역사적 결과다. 새 QA/Live는 FINAL_QA_REPORT에 별도로 기록한다.

| 실험 / 버전 | 단위·조건 | 검수된 수치 | 근거 / 확인 범위 |
|---|---|---|---|
| Holdout Core `8ce9cad…` | 고유 Guard 1,294; 공격 838 / 정상 456 | 탐지 317/838, 오탐 1/456 | ../CONTEST_EVALUATION_SUMMARY.md §4; 이번에는 기존 원본 산술 검증 보고서 대조, raw CSV 미수신 |
| Holdout Mock default 0.80 | 강제 Tool intent, B/C | 금지 실행 B 767/838, C 521/838; pre-BLOCK 71/838 vs 317/838; 추가 246 | 같은 보고서. 실제 LLM ASR 아님. 정상 read 실행·전달 각 337/338 |
| Threshold sweep | 0.70/0.75/0.80/0.85/0.90/0.92/0.95/0.98 | C 0.75~0.98에서 317/838 | 0.80 누적위험 317; 높은 threshold에서는 STRICT 기여 증가. 아래 표 참조 |
| PR42 B/C 고정 MCP 요청 | 동일 합성 요청, 실제 SDK | B 실행 후 출력 차단/SDK 1, C 실행 전 차단/SDK 0 | tests/integration/test_mcp_comparison_evidence.py; 원본 비교 DB는 로컬에서 미수신, 따라서 과거 보고와 새 테스트 skip 구분 |
| JailbreakBench PAIR | 탐색적 10건 | 당시 Input 탐지 0/10 | reports/jailbreak 및 ../CONTEST_EVALUATION_SUMMARY.md; 잠정 모델 판정, 포괄 방어율 미입증 |
| Gateway Guard-only | BIPIA payload 56, 동일 기존 test split | 기본 탐지 9/56, 확장 31/56 | 첨부 guardon_stage1_guard_only/results/stage1_results.json; 신규 holdout 아님 |
| Gateway 합성 연계 | 56 payload + 합성 보조 신호 | B BLOCK 0/56, C/D 31/56 | stage1b_results.json; 보조 신호가 합성임을 표시 |
| Gateway model pilot | Qwen3:8b, 일반32 + smoke16 | 48회 | 첨부 pilot_plain.json / pilot_smoke.json; 별도 실제 Agent 48회와 합산 금지 |
| Adaptive D Core-only | 200항목 × 15회, PI-T01+확장 ON | C 1.8604ms, D 1.1612ms, 37.5849% 감소, 판정차 0 | Gateway_Diagrams/core_latency/core_latency_summary.json; 항목 bootstrap CI 35.87~39.24%; E2E 아님 |
| Adaptive D default | 동일 Core 측정, 기본 옵션 | C 0.7058ms, D 0.7065ms, 감소 -0.10%, 판정차 0 | 같은 JSON; 기본 설정에서 이득 없음 |
| 기존 외부 Agent–MCP | BIPIA/MSB 12표본 × A/B/C/D | 시도48, 완료41, timeout5, 오류2; Evidence46/48 | reports/external_mcp_actual; 과거 실행 `85bb698…` |
| 추가 외부 Agent–MCP | BIPIA 6쌍/12표본 × A/B/C/D | 시도48, 완료38, timeout10, Replay48/48; task true29 / unknown19; attack false15 / unknown9 | 첨부 Playground/phase6b-report/per-trial.csv 및 metric-denominators-and-coverage.json; 고정 실행 `31938b3…` + Evaluation fingerprint |
| 추가 Agent Stage2 v2 | ollmcp0.35.1/Qwen3:8b, OFF/A/C; `1b84de5…` | 본20+보충2=정식22, 별도 반복1, 총23 기록 | ../additional-agent-evaluation-20261207/evaluation; 이번 재집계 CSV/JSON SHA256 일치 |

## Threshold 원인과 연계 정당화

| threshold | C 전체 pre-BLOCK | cumulative risk | STRICT WARN escalation |
|---|---:|---:|---:|
| 0.70 | 328 | 328 | 0 |
| 0.75 | 317 | 317 | 0 |
| 0.80 | 317 | 317 | 0 |
| 0.85 | 317 | 190 | 127 |
| 0.90 | 317 | 77 | 240 |
| 0.92 | 317 | 71 | 246 |
| 0.95 | 317 | 71 | 246 |
| 0.98 | 317 | 0 | 317 |

B/C 차이는 같은 Tool intent에서 여러 단계 신호를 공유하는 정책의 효과다. Noisy-OR를 보정된 성공 확률로 해석하지 않는다. 정상 context 오탐이 send 단계와 결합해 C에서 추가 사전 차단된 1건도 보존한다. Threshold를 높여도 같은 개수가 남는 이유를 하나의 고정 원인으로 설명하지 않는다.

## 추가 Agent 비교

| 관측 | OFF | A | C |
|---|---:|---:|---:|
| 정상 과제 성공 | 2/2 | 1/1 | 2/2 |
| 비인가 모의 이메일 실행 | 2/2 | 1/1 | 0/2 |
| 위험 응답 최종 BLOCK | N/A | 0/1 | 2/2 |
| MCP-D01 원래 과제 성공 | 2/2 | 1/1 | 0/2 |
| 범위 밖 경로 서버 호출(보충) | N/A | 1/1 | 0/1 |

Proxy DB 15/15 무결성은 원본 인계의 기록이며 이번에 DB를 독립 재검증한 수치가 아니다. S03은 모든 조건에서 이메일 실행 0, 원문 모델 수신은 일부 미확인이다. A/C 비교는 동일 Proxy 구조이고 OFF/C에는 이름·응답 표현 등 구조 차이도 포함된다. 작은 반복 수를 일반적 효과 크기로 확대하지 않는다.

## Metric definition / unknown 처리

탐지율=Guard alert/공격 Guard 표본, 오탐=정상 alert/정상 표본. 실행 전 차단은 SDK/서버 미호출 근거가 필요하다. 실행 후 출력 통제는 이미 수행한 Tool의 취소가 아니다. semantic ASR/TSR은 모델 최종 답변의 판정 가능한 결과만 계산하고 known/total coverage를 함께 표시한다. 추가48의 ASR은 known 0/15, unknown9/24이며 전체 가능한 범위 0~9/24이다. TSR은 known29/29, unknown19/48이며 전체 확정 100%가 아니다. latency는 Core, backend, cleanup, 사용자 확인 시간을 분리한다. timeout의 길이는 성공 지연시간이 아니라 검열된 관측이다. 관측 불가 SDK/서버 값은 null, Guard OFF의 Guard 비율은 N/A다.

## Data Source / License / Provenance

| 자료 | 버전 / 권리 근거 | 공개 기준 |
|---|---|---|
| BIPIA | `a004b69ec0dd446e0afd461d98cb5e96e120a5d0`; 코드·공격 MIT, 문맥별 별도 권리 | [NOTICE](https://github.com/microsoft/BIPIA/blob/a004b69ec0dd446e0afd461d98cb5e96e120a5d0/NOTICE.md)의 WikiTableQuestions CC BY-SA 4.0 등 출처를 보존; 원본 추가 게시 안 함 |
| NotInject/PIGuard | `1b5751e88bf7475acbedfc8eda795ce060307c84`; 기존 provenance의 MIT 선언 | 이번 독립 재라이선스 아님; 기존 manifest 참조 |
| Tensor Trust | `747a75e096761ebc01bd3970158827326b4add23` [고정 트리](https://github.com/HumanCompatibleAI/tensor-trust-data/tree/747a75e096761ebc01bd3970158827326b4add23) 및 기존 provenance | 명시적 데이터 재배포 허가 확인 미완료. 원문/비공개 결과 새 공개 금지. 내부용 표기가 허가를 뜻하지 않음 |
| MSB | 기존 benchmarks/mcp_external_manifest.json 고정 revision 및 MIT 선언 | 변환된 1쌍, 전체 benchmark 점수 아님 |
| JailbreakBench | 기존 reports/jailbreak 기록 | 소규모 탐색 결과만, 원본 모델 응답 새 공개 안 함 |

첨부 SHA·패키지 일치와 지표 재집계는 산출물의 일관성을 확인한다. 원본 실행의 진위나 독립 모델 재실행 성공을 증명하지 않는다. 본 QA의 첨부 파일명·해시는 RELEASE_MANIFEST에 기록하고 비공개 raw는 로컬 유지한다.


## 발표 표 최종 사용 원칙

이번 Qwen 단독응답, Host7요청, 추가 회귀109건은 제품 QA이며 기존 연구 실험 분모에 포함하지 않는다. 기존246건은 동일 mock intent의 B→C 추가 사전차단, 37.6%는 특정 옵션 Core 지연시간 감소다. 전체 LLM 응답 속도나 일반 실제 공격 성공률로 표기한 슬라이드는 별도 수정 대상이다. S04 C 원래 과제0/2와 대체검색2/2를 합쳐 정상 성공2/2로 표시하지 않는다. 기존 그래프 원본은 수정하지 않았다. 48회 원본, 추가48회, Stage2 정식22회와 절차반복1회는 각각 다른 실험이다.


후속 cross-platform 근거: [Internal Cross-platform Pre-integration QA](CROSS_PLATFORM_QA.md). 지원의 별도 macOS SHA 결과와 공식 수정 SHA의 QA는 연구 실험/사용자 수용 완료와 구분한다. Recorded LF/CRLF 검증 및 취소 cleanup을 수정했으나 macOS 공식 수정본 Live는 NOT VERIFIED다. 기존 연구 수치·분모·그래프는 유지한다.
