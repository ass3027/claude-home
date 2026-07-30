---
name: project-review
description: Orchestrate an end-to-end project code review — detect metadata, audit across quality/security/bug/build, organize findings into issue drafts, and publish them to GitLab. Runs child skills in sequence with an approval gate before publishing. Use when asked to review/inspect a project (web-be, web-fe, link, etc.) and file the results as issues.
argument-hint: [project-path]
disable-model-invocation: false
allowed-tools: Bash Read Write Glob Grep Skill
---

# project-review (오케스트레이터)

프로젝트를 검수하고 발견사항을 GitLab 이슈로 발행한 뒤, 그 이슈를 다시 작업으로 되먹여 **하나의 루프로 닫는** 전체 흐름을 조율한다. 각 단계는 child skill로 분리되어 있으며, 이 skill은 순서와 **단계별 승인**을 담당한다.

> 중첩 skill은 자동 발견되지 않으므로, 아래 child들은 각각 독립 skill로 설치되어 있고 여기서 `/이름`으로 명시 호출한다.

## 대상

- `$1` (project-path): 검수할 프로젝트 루트. 생략 시 현재 디렉토리.
- 모노레포(여러 하위 프로젝트)면 **하위 프로젝트별로 1회씩** 이 skill을 순차 실행한다. 한 번에 하나만 다룬다.

## 실행 순서

### 0단계 — 메타데이터 (최초 1회)

`<project>/.claude/.review-meta.json` 캐시가 있는지 확인한다. 없으면:

→ **`/review-analyze-metadata <project-path>`** 호출.

결과(stack, buildCmd, tracker, gitlab 정보, reviewDir, agentsDoc)를 읽는다. 이후 단계는 이 메타에 의존한다.

### 1단계 — 검수 (4영역)

[references/checklist.md](references/checklist.md)를 로드하고, 메타의 `stack`에 해당하는 항목 + 공통 항목을 점검한다. 4영역을 모두 다룬다:

- **quality** — 구조/계층 분리, 중복, 네이밍, 책임, 죽은 코드
- **security** — 인증/인가, 시크릿 노출, 입력 검증, 암호화 사용
- **bug** — 잘못된 동작, 누락된 예외처리, 엣지 케이스, 동시성
- **build** — 빌드/배포/설정/의존성

검수 시 원칙:
1. `agentsDoc`(CLAUDE.md/AGENTS.md)가 있으면 **먼저 읽고**, 그 프로젝트 고유 규칙 위반도 finding으로 잡는다.
2. 가능하면 `buildCmd`로 실제 빌드를 1회 시도해 빌드/설정 문제를 직접 확인한다.
3. 모든 finding은 **근거(파일:라인)** 를 갖춘다. 근거 없는 추측은 finding으로 올리지 않는다.
4. 검수 리포트를 `<reviewDir>/`에 마크다운으로 남긴다(기존 리포트 컨벤션이 있으면 따른다).

규모가 크면 `Explore`/`Plan` 서브에이전트로 영역을 나눠 탐색하되, 최종 판단과 finding 정리는 이 skill이 모은다.

### 2단계 — Task 정리

→ **`/review-organize-tasks <project-path>`** 호출. 1단계 findings를 전달한다.

산출물: `<project>/.claude/review-issues-<YYYYMMDD>.md` (severity×area 분류, 라벨/우선순위/근거 포함).

### 3단계 — 승인 게이트 (필수)

초안 목록을 사용자에게 **표로 요약**해 제시한다(건수, severity 분포, 제목들). 그리고 멈춘다.

- 사용자가 수정·제외를 요청하면 초안 파일을 갱신한다.
- 명시적 발행 승인이 있기 전에는 **절대 4단계로 넘어가지 않는다.**

### 4단계 — 발행

→ **`/review-publish-issues <project-path>`** 호출.

- 토큰(`$env:GITLAB_TOKEN`)이 없으면 발급/주입 방법을 안내하고 대기.
- 먼저 `--dry-run`으로 보여준 뒤, 확정되면 실제 발행.
- 발행 결과(이슈 번호/URL)를 초안 파일에 반영하도록 안내.
- 발행 시 GitLab 웹훅으로 카카오워크 팀 채널에 알림이 전송된다(연동 구축 시).

### 5단계 — 작업 되먹임 (루프 닫기, 선택)

발행에서 끝내지 않고, 발행된 이슈를 다시 작업으로 되먹여 **파이프라인을 루프로 닫는다.**
사용자가 이어서 개선 작업에 착수하려 할 때:

→ **`/review-import-issues <project-path>`** 호출.

- 열린 이슈를 조회해 **severity 정렬 task 목록**으로 정리한다(critical → low).
- **승인 게이트**: task 목록을 제시하고 멈춘다. 사용자가 작업 순서를 확정한 뒤 착수.
- 착수한 task는 이슈 본문을 근거로 계획을 세우고, 프로젝트 개발 규율(`agentsDoc`)이
  있으면 그 커밋·검증 사이클을 따른다.
- 개선이 반영되면 다시 1단계(검수)로 돌아가 루프가 순환한다.

## 진행 원칙

- **단계마다 사용자 확인.** 자동으로 끝까지 달리지 않는다(특히 3→4 발행).
- git 커밋은 하지 않는다(사용자 명시 요청 시에만).
- 한 프로젝트가 끝나면 다음 프로젝트로 넘어갈지 사용자에게 묻는다.

## child skill 요약

| 단계 | skill | 책임 |
|------|-------|------|
| 0 | `/review-analyze-metadata` | 스택·tracker·경로 감지, 1회 캐시 |
| 2 | `/review-organize-tasks` | findings → 분류된 이슈 초안 |
| 4 | `/review-publish-issues` | GitLab REST API 발행 |
| 5 | `/review-import-issues` | 발행 이슈 → severity 정렬 task, 작업 되먹임(루프 닫기) |
