# 저장소 길잡이

처음 보는 사람은 `src/`, `presentation-ui/`, `examples/customer/` 세 곳부터 보면 됩니다. 현재 구현, 연구 근거, 이전 UI를 아래처럼 구분합니다.

## 현재 구현

| 경로 | 역할 | 언제 보는가 |
|---|---|---|
| `src/security/` | Guard·플러그인 관리·단계 간 보안 판단 | 무엇을 검사하는지 확인 |
| `src/runtime/` | Gateway·MCP Client/Proxy·실행 통제 | Agent와 Tool이 어떻게 연결되는지 확인 |
| `src/evidence/` | 실행·판정 근거 수집과 저장 | 기록 형식과 저장 흐름 확인 |
| `src/evaluation/` | 저장된 기록 분석·평가 | 지표 계산과 분석 흐름 확인 |
| `shared/` | 모듈 간 공통 계약·Enum·스키마·ID | 데이터 구조를 변경하거나 연결할 때 |
| `presentation-ui/` | React 공식 포털·Recorded Playground·Dashboard | 웹 화면을 수정할 때 |
| `examples/customer/` | 고객 Library·Proxy 예제, 정책 YAML, Host 설정 | 내 Agent에 연결할 때 |
| `examples/` 나머지 | 실행·시연·실험별 진입점 | 목적에 맞는 실행 예제를 찾을 때 |
| `tests/` | 단위·계약·통합·E2E 검증 | 구현을 수정한 뒤 필요한 범위를 확인할 때 |

## 연구 근거와 보조 도구

| 경로 | 역할 | 보존 기준 |
|---|---|---|
| `reports/` | 실험 결과·실행 관측 | 다른 실험·SHA의 수치를 합산하지 않음 |
| `benchmarks/` | 평가 목록·출처·조건·제외 기준 | 무결성 해시와 경로를 임의 변경하지 않음 |
| `scripts/` | 검사·평가·집계·그래프 생성 도구 | 이름만 보고 전체 평가를 재실행하지 않음 |
| `docs/` | 설계·설치·QA·실험 해석 | [문서 목차](README.md)에서 현재 안내와 과거 보고 구분 |
| `schemas/` | Playground 입출력 **제안** JSON Schema | `shared/`의 실행 계약 전체와 혼동하지 않음 |

## 이전 화면·인계 자료

| 경로 | 내용 | 현재와의 관계 |
|---|---|---|
| `demo/` | 이전 Streamlit Dashboard·Workbench·데모 | 현재 공개 웹은 `presentation-ui/`; 이전 데모는 보존 |
| `dashboard_handoff/` | 과거 Tuning·Holdout 집계·검토 보고·그래프 | 원자료와 수치의 출처를 확인하는 인계 패키지 |
| `docs/assets/` | 문서용 그림·화면 | 시점별 화면이 함께 있으므로 해당 문서 기준 확인 |
| `docs/final-release/` | 엔진 통합·QA 종료 당시 보고와 고객 가이드 | 보고서의 테스트 수치는 명시된 SHA에만 적용 |
| `docs/portal/` | 포털·영상·UI 검토 기록 | 승인 전 기록과 실제 병합·배포 이력을 구분 |

이번 정리에서는 폴더를 이동하거나 연구 자료를 재작성하지 않았습니다. 경로를 참조하는 코드·문서·해시 검증을 그대로 유지하기 위해 안내를 먼저 정리했습니다.

## 루트 설정 파일

- `pyproject.toml` / `uv.lock`: Python 의존성과 고정 설치 버전.
- `.python-version`: Python 기준 버전.
- `.env.example`: 환경변수 설정 예시. 실제 비밀값을 넣는 파일이 아님.
- `.gitattributes` / `.editorconfig`: 줄바꿈·파일 표현 규칙.
- `.gitignore`: 가상환경·캐시·로컬 DB 등 Git 제외 대상.
- `.github/`: Pages 배포 workflow와 PR 템플릿.
- `.streamlit/`: 이전 Streamlit 화면 설정.

로컬의 `.venv/`, `.pytest_cache/`, `.ruff_cache/`, `__pycache__/`, 프런트엔드 `node_modules/`는 개발용 파일입니다. 공개 저장소의 제품 폴더와 구분하세요.

## 브랜치 사용

`main`은 최종 발표 통합본, `dev`는 통합 및 기존 Pages 자동 배포 기준입니다. 앞으로 변경할 때만 짧게 작업 브랜치를 만들고 PR로 반영합니다. 예전 담당자별 브랜치를 계속 사용하는 방식은 종료합니다.

병합된 브랜치 이름을 지워도 main에 포함된 커밋·파일과 PR 이력은 남습니다. 삭제 전 이름·SHA 및 보존 사유는 [정리 기록](maintenance/BRANCH_CLEANUP.md)에 있습니다. 보존 브랜치를 임의로 병합하면 과거 구현이나 미완료 작업이 다시 들어올 수 있으므로 별도 검토가 필요합니다.
