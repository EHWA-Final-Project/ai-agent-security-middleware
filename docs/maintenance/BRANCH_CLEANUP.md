# 브랜치 정리 기록 · 2026-12-18

원격 56개 중 main에 이력이 포함되고 열린 PR의 head/base가 아닌 작업 브랜치 48개를 정리 대상으로 확인했습니다. 이름과 삭제 전 commit SHA는 [전체 기록](branch-cleanup-20261218.json)에 남깁니다. 실행 완료 여부는 JSON의 `status` 필드를 따릅니다.

## 보존 브랜치

| 브랜치 | 이유 |
|---|---|
| `main` | 최종 발표 통합본 |
| `dev` | 통합·기존 Pages 배포 기준 |
| `customer-deployment` | 열린 PR #55의 head |
| `feat/mcp-gateway` | 열린 PR #55의 base |
| `demo/mcp-professor-20261120` | main 조상 이력으로 확인되지 않음; 열린 PR #41 |
| `qa/mcp-sprint1-20261119` | main 조상 이력으로 확인되지 않음; 열린 PR #39 |
| `feat/platform-demo` | main 조상 이력으로 확인되지 않음; 열린 PR #14 |
| `feat/jiwon-runtime-e2e` | main 조상 이력으로 확인되지 않아 별도 비교 필요 |

열린 PR은 닫거나 다시 병합하지 않았습니다. main에 이력이 있다는 것은 별도 통합 PR을 통해 이미 반영됐을 수 있다는 뜻이며, 원래 PR의 상태와는 다릅니다. 보존된 네 미통합 브랜치의 변경이 모두 빠졌다고 단정하지 않습니다.

삭제는 원격 브랜치 참조에만 적용합니다. main에 포함된 커밋·파일, PR 이력, 태그는 보존합니다. 원격 SHA가 사전 기록과 달라지면 삭제하지 않도록 expected SHA를 지정합니다. 기록한 SHA는 main에서 도달 가능한지 확인했습니다.

필요한 과거 브랜치를 복구하려면 기록에서 이름과 SHA를 확인한 뒤, main을 fetch한 저장소에서 다음처럼 복구할 수 있습니다.

```sh
git fetch origin main
git branch <복구할-브랜치명> <기록된-commit-SHA>
git push origin <복구할-브랜치명>
```

저장소 폴더와 연구 데이터는 옮기거나 삭제하지 않았습니다. README 구조도, 문서 목차, 과거 문서 안내만 추가했습니다. 직접 수정한 팀 표도 보존했습니다. 정리 작업 자체의 임시 브랜치는 main 반영 후 삭제합니다.
