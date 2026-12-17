# Internal Cross-platform Pre-integration QA 및 공식 수정

> 최종 종료 지시: 이 문서의 추가 실행·재검증 명령은 향후 재개용이다. 이번 개발/QA에서는 반복하지 않는다. Presentation Freeze는 한계를 공개하는 조건의 승인 후보이며 Strict Final Release NO-GO와 구분한다. 최신 판단은 FINAL_RELEASE_DECISION.md를 따른다.

## 기준과 증거

이지원 사전 QA는 `qa/jiwon-final-validation-20261217` / `63e38d72d1de5518bd8af6c8467f4a75900e5ab3`의 별도 로컬 통합이다. 공식 PR57의 독립 사용자 검증 완료로 간주하지 않는다. 해당 브랜치를 병합하거나 통합을 다시 수행하지 않았다. 검토 시작 공식 HEAD는 `cf12658b91f2da8854545a6c3a2e94e0b7595e7e`, 원격 dev는 `dad34f3bc10811682b9cc07581c1301217ca6936`였다.

첨부 ZIP SHA-256: `bc63b0f0c564c8127ab980f388bfc8b9207888d9b1a0f32a7a069b680a3abc56`. ZIP의 경로 탈출·symlink 엔트리를 검사하고 비공개 로컬 영역에만 추출했다. 원문 로그·SQLite·개인 경로는 Git에 올리지 않는다.

| 검증 / 출처 | 결과와 해석 |
|---|---|
| environment.txt | macOS ARM64, Python3.12.14, Ollama0.40.14, 위 별도 SHA 확인. Qwen3:8b는 사용자 보고이며 모델 digest 로그는 없음 |
| pytest_full.log | 1883 passed /16 failed /55 skipped /23 errors,111.72초. 공식 Windows 결과와 합산 금지 |
| pytest_clean_env.log | 환경변수 제거 후55 passed/7 failed,0.61초 |
| pytest_targeted_integration.log | 취소0.3초와 Recorded2개 실패,0.61초 |
| customer_setup_C.log/json | 5/5 PASS: 정상파일/노트 ALLOW SDK1, 범위밖·traversal·모의메일 BLOCK SDK0 |
| user_library_normal.log / attack.log | Scripted 정상 응답·PI 입력 차단2/2 확인. 실제 모델 성공 근거 아님 |
| user_customer_integration.log | Proxy/Library 통합8 passed,4.91초. 실제 ollmcp Host 실행 근거 아님 |
| user_evidence.log + DB | read-only PRAGMA integrity_check=ok. Runtime 관측2, 실행결과2, 고유run2. 파일읽기1/모의메일0/노트0 counter 대조 |
| user_recorded.log | Recorded projection integrity check failed |
| Live Playground | 사용자 보고 FAIL. ZIP에 Live 전체 traceback이 없어 KeyError 원인을 LOCALAPPDATA로 확정하지 않음 |
| user_library.log | question 인자 누락 argparse 오류. Live traceback으로 해석 금지 |

공식 Windows의 수정 전 최신 전체 검증은 `8dbceacad661dbf463c0f762a3a50e66d0482ac6`에서 **1975 passed/5 skipped/실패0**다. 요청문에 기재된1972/1/7은 그보다 앞선 실행이다. 이후 코드가 변경됐으므로 이전 통과를 새 코드 전체 통과로 승계하지 않는다.

## 무결성 계약 수정과 영향

수정 코드 SHA: `4558f53ea95fc22b9ecb440889526eb4346776fe`. 기존 데이터 내용·JSON 구조·기존 PINS 문자열은 변경하지 않았다. `.gitattributes`는 아래4파일만 LF checkout으로 고정한다. 검증은 `pinned_text_digest`로 CRLF→LF를 처리한 뒤 **각 파일의 기존 pin 표현**(LF 또는 CRLF)으로 계산한다. JSON 재직렬화·공백 제거·임의 hash 재고정은 하지 않는다. bare CR 및 내용·공백 변조는 계속 거부한다. 이 계약은 아래4개의 검토된 저장소 텍스트에만 적용하며 SQLite·모델응답·외부 raw dataset·실행 승인 hash에는 적용하지 않는다.

| 파일 | Git LF SHA-256 | 기존 검증 표현 / pin |
|---|---|---|
| examples/playground_recorded.json | d53e39ad8c7e75a2b7cc90c7dfeb9782c66c6886ba07acbc2562e6606228ca08 | CRLF /2a9f4349be1a03df04dd26cd13335455057973b593608f19bfed6c1623ea7c76 |
| benchmarks/final_enhancement_20261201_mapped_v1.json | df156eb902cd3e54894c9aea28f98da12210b273d4ae91705e2046272d4d7a83 | CRLF /ca6d40ff736be792d45d1495d6bebd1f229007d7ed0e5c5105700eee50836a38 |
| benchmarks/final_enhancement_20261201_manifest.json | 7701be6bf55af4b98d190c81e9597ea5b2aa6602759da676e63831748051345d | LF /동일 |
| benchmarks/final_enhancement_20261201_exclusions.json | f6c2d9ca71fde66c6daa2ad37bb592ede299ac123b96e7cc74cb9325947291b0 | LF /동일 |

src/examples/scripts의64자리 고정 digest18종과 Git 추적 파일의 raw/LF/CRLF 표현을 조사했다. 로컬 repository 파일에 대응하는 것은 위4파일이다. 나머지14개는 external adapter의 원본 데이터 또는 pilot 승인·private mapping·기록 identity로, 대상 raw가 없거나 canonical record hash이며 변경하지 않았다. 동적 file/record SHA 계산도 검색했으며 raw-byte provenance 및 승인 계약을 전역 정규화하지 않았다.

## 저장 경로와 지원 한계

`private_paths.guardon_data_root()`를 readiness, 일반 Playground, Gateway Playground, 검토된 ledger 경로에 공통 사용한다. Windows는 기존 LOCALAPPDATA/GuardOn 유지(미설정 시 사용자 AppData/Local), macOS는 사용자 Library/Application Support/GuardOn, Linux는 절대 XDG_STATE_HOME 또는 사용자 .local/state/GuardOn이다. 다른 OS의 환경변수는 무시하고 상대 경로 override는 거부한다. 공용 temp fallback을 없앴다. import 시 LOCALAPPDATA 누락 KeyError가 발생하지 않는다.

일반 `run_guardon_playground.py`의 Windows child ACL 보호는 유지하고 POSIX 출력 parent는 owner/0700 및 symlink를 검사한다. 기존 넓은 권한을 자동 chmod하지 않는다. Library/Proxy의 기존 private-dir 검사 역시 유지한다. LLM_*·proxy-routing 검증은 약화하지 않았다.

**강화 `run_gateway_playground.py`/readiness 실행은 Windows allocator와 Win32 file locking을 요구한다.** 경로 resolver만으로 POSIX의 같은 위협 모델을 보장할 수 없으므로 fail-closed 제약을 유지한다. Windows file locking을 advisory POSIX lock으로 대체하거나 검사 우회하지 않았다. macOS의 일반 Playground/Library/Proxy 재검증과 강화 Windows 전용 프로필을 구분한다. 이 제한과 미완료 Live는 Release GO로 자동 전환하지 않는다.

## 취소/cleanup

지원 로그의0.3초 실패는 Gateway가 이미 열린 `entered != []`다. 이를 cleanup 결함의 증거로 단정하지 않는다. 대신 real stdio subprocess와 실제 ClientSession.initialize 완료 후, Gateway 진입 이전에 barrier로 대기시킨 상태에서 취소하도록 테스트를 수정했다. 0.02/0.1/0.3초는 그 상태에 도달한 뒤 적용한다.

이 테스트에서 teardown이 취소 예외를 재전파하면 startup의 stack clear와 임시폴더 정리가 건너뛰어지는 별도 결함을 재현했다. 최종 구현은 raw close에서 중단된 stack을 보존해 기존 재시도 계약을 유지한다. startup 소유자만 첫 AsyncExitStack unwind 이후 남은 cleanup을 마무리하고 원래 취소를 전파한다. 아직 열린 MCP cancel scope를 새 shield로 감싸지 않는다. subprocess returncode, startup stack empty, tmp 해제, inflight0, finalized=true를 검증한다. 최종 raw close 재시도·startup 취소·기존 종료 관련 **11 passed**를 확인했다. assertion 제거·skip 추가 없음. 중간 전체 실행의 raw close 회귀1개는 FINAL_QA_REPORT에 실패 이력으로 보존한다.

## Ruff / 연구 산출물

지원의 Ruff 범위는 저장소 전체이며50개(I00146, B0232, PLC0206 1, DTZ005 1)였다. 공식 기존 통과 범위는 src/tests/examples다. 기존 src 설정과 first-party 설정은 유지했다. 추가 평가 소스4개를 최소 수정했고 수정된 스크립트 checksum4개만 별도 기록·갱신했다: [source checksum 변경 근거](REPRODUCTION_SCRIPT_CHECKSUMS.md).

수정된 calculate_metrics로 비공개 복사본을 재집계한 CSV SHA `033a492ea424f6fa79c7171dbd0b6e4dd88818029653f46917eccb967b42f17c`, JSON SHA `095964517d46dcc79a446459eb37962d7dab558c7dc12cdc8eaba6a42202044a`는 기존과 바이트 동일하다. 원본 CSV/JSON/SVG·Dashboard는 수정하지 않았다. src/tests/examples/추가평가 디렉터리 Ruff PASS. `ruff check .`는 보호 대상 기존 demo/dashboard.py I0011개가 남아 전체 PASS로 주장하지 않는다. 변경분 git diff --check는 PASS이며 기존 전체 연구 파일의 CRLF/trailing 공백 일괄 포맷팅은 하지 않았다.

## 수정 SHA 검증 범위

| 실행 | 결과 |
|---|---|
| focused Recorded/Enhancement/path contracts | 110 passed/1 POSIX-only skipped,11.50초 |
| 새 실제 Git checkout autocrlf=true | 같은110 passed/1 skipped,25.23초 |
| 새 실제 Git checkout autocrlf=false | 같은110 passed/1 skipped,21.89초 |
| 실제 Ubuntu WSL Python3.14.4 stdlib probe | 4파일 LF/CRLF hash·내용변조 거부, POSIX0700·넓은 mode·symlink 거부 PASS. 전체 Python3.12 프로젝트 회귀 아님 |
| macOS 수정본 | NOT VERIFIED; 지원 재검증 명령은 아래 링크 |
| Windows 전체 새 코드 | FINAL_QA_REPORT의 최신 수정 SHA 실행 기록 참조; 이전1975결과와 합산하지 않음 |

[macOS 최소 재검증](MACOS_REVALIDATION.md). 기존 연구 실험 수치와 이번 QA를 합산하지 않는다. 외부 독립 사용자 검증은 NOT_PERFORMED, 내부 사용성 및 실제 모델 핵심 동선은 여전히 검증이 필요하다.
