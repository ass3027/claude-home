---
name: review-organize-tasks
description: Organize raw code-review findings into structured, deduplicated issue drafts — classified by severity × area, each with title, body, evidence, labels, and priority. Produces a drafts file that /review-publish-issues consumes. Second step of /project-review.
argument-hint: [project-path]
allowed-tools: Read Write Glob Grep
---

# review-organize-tasks

검수 발견사항(raw findings)을 구조화된 **이슈 초안**으로 정리한다. `/project-review`의 두 번째 단계. 단독 실행 시에는 검수 리포트 파일을 입력으로 받는다.

## 입력

- `$1` (project-path): 대상 프로젝트 루트. 생략 시 현재 디렉토리.
- 검수 발견사항: parent skill이 전달한 in-context findings, 또는 `<reviewDir>/`의 최신 리포트 파일.
- 메타: `<project-path>/.claude/.review-meta.json` (없으면 먼저 `/review-analyze-metadata` 실행 권유).

## 분류 체계

### 심각도 (severity)

| 레벨 | 기준 |
|------|------|
| `critical` | 보안 취약점, 데이터 유실/손상, 인증·권한 우회, 운영 중단 |
| `major` | 명백한 버그, 잘못된 동작, 누락된 예외처리, 심각한 설계 결함 |
| `minor` | 코드 품질, 중복, 네이밍, 가독성, 사소한 개선 |

### 영역 (area)

`quality` · `security` · `bug` · `build` (검수 4영역과 일치)

## 처리 절차

1. **수집**: findings를 모두 모은다. 각 finding은 반드시 **근거(파일:라인)** 를 가져야 한다. 근거 없는 항목은 "추정"으로 표시하거나 제외.
2. **중복 제거**: 같은 원인/위치를 가리키는 항목을 병합한다. 병합 시 가장 강한 severity를 채택.
3. **분류**: 각 항목에 `severity` × `area` 부여.
4. **우선순위**: `critical` → `major` → `minor` 순. 동급 내에서는 영향 범위(영향 받는 파일/사용자 수)로 정렬.
5. **이슈 초안 작성**: 아래 템플릿(`templates/issue-draft.md`)에 맞춰 항목별로 작성.
6. **저장**: `<project-path>/.claude/review-issues-<YYYYMMDD>.md` 에 전체 초안 목록을 기록.

## 라벨 매핑 (GitLab)

각 초안은 `labels` 필드에 다음을 조합한다:
- severity: `severity::critical` | `severity::major` | `severity::minor`
- area: `area::security` | `area::bug` | `area::quality` | `area::build`

(GitLab scoped label 형식. tracker가 github면 `severity:critical` 형태로 변환은 publish 단계에서 처리.)

## 출력 형식

초안 파일은 항목마다 다음 머리말 블록 + 본문으로 구성한다. `/review-publish-issues`가 이 블록을 파싱한다.

```
## [<severity>][<area>] <제목>
- labels: severity::<x>, area::<y>
- priority: <n>
- evidence: <path:line>, <path:line>

<본문 — 문제 설명 / 근거 / 제안 수정 방향>
```

세부 템플릿은 [templates/issue-draft.md](templates/issue-draft.md) 참고.

## 주의

- **승인 게이트**: 초안 파일을 만든 뒤 사용자에게 목록을 요약 제시하고, 발행 전 반드시 확인을 받는다. 이 skill은 발행하지 않는다(그건 `/review-publish-issues`의 책임).
- 근거 없는 막연한 "개선하면 좋음"류는 minor로도 올리지 말 것. 모든 항목은 행동 가능(actionable)해야 한다.
