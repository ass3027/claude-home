---
name: review-import-issues
description: >-
  발행된 GitLab 이슈를 다시 조회해 우선순위 정렬된 task 목록으로 정리하고, 사용자
  승인을 받은 뒤 첫 task 작업을 시작하는 스킬. 코드 리뷰 파이프라인(project-review →
  review-publish-issues)의 마지막 고리로, 발행된 이슈를 개발 사이클로 되먹여 루프를
  닫는다. 사용자가 "gitlab 이슈에서 작업 시작", "발행한 이슈 가져와서 task로 정리",
  "이슈 기반으로 작업 착수", "/review-import-issues" 등을 언급할 때 사용한다. tracker가
  gitlab이고 .review-meta.json 이 존재하는 프로젝트를 대상으로 한다.
argument-hint: [project-path] [--labels <filter>]
allowed-tools: Bash Read
---

# review-import-issues

발행된 **GitLab 이슈를 조회해 작업 착수용 task 목록으로 정리**하고, 승인 후 개발을
시작한다. 코드 리뷰 파이프라인의 마지막 단계 — 여기서 흐름이 **하나의 루프로 닫힌다**:

```
project-review(분석) → publish-issues(발행) → GitLab ↔ 카카오워크(알림)
        ▲                                                         │
        └──────────── review-import-issues(이슈→task→작업) ◀──────┘
```

## 사전 조건

1. **메타**: `<project-path>/.claude/.review-meta.json` 에 `tracker: gitlab`,
   `gitlab.host`, `gitlab.projectPath` 가 있어야 한다. 없으면 먼저
   `/review-analyze-metadata` 를 실행한다. (`review-publish-issues` 와 동일한 메타를 공유.)
2. **토큰**: `$env:GITLAB_TOKEN` 에 `api` (또는 최소 `read_api`) scope의 Personal
   Access Token. 없으면 안내: GitLab → Edit profile → Access Tokens → 생성 후
   세션에서 `! $env:GITLAB_TOKEN="<token>"` 로 주입. (커밋 파일/.env에 넣지 말 것.)

## 동작

### 1. 이슈 조회 → task 정리

**Python 스크립트로 조회한다** (`requests` 필요). PowerShell 5.1은 응답을 latin-1로
디코딩해 한글이 깨지므로 사용하지 않는다(거짓 음성 유발).

```bash
# 열린 이슈 전체를 우선순위 정렬해 사람이 읽을 목록으로
python "${CLAUDE_SKILL_DIR}/scripts/gitlab_list_issues.py" \
  --project-path "<project-path>"

# 특정 라벨만 (예: 보안 critical 먼저)
python "${CLAUDE_SKILL_DIR}/scripts/gitlab_list_issues.py" \
  --project-path "<project-path>" \
  --labels "severity::critical"

# 후속 자동화를 위해 JSON 으로
python "${CLAUDE_SKILL_DIR}/scripts/gitlab_list_issues.py" \
  --project-path "<project-path>" --json
```

스크립트는 `GET /projects/:id/issues?state=opened` 를 페이지네이션으로 수집하고,
scoped label `severity::{critical|high|medium|low}` 를 기준으로 정렬한다(같은 등급이면
iid 오름차순). severity 라벨이 없는 이슈는 최하위로 둔다.

### 2. task 목록 제시 (승인 게이트)

정렬된 목록을 **사용자에게 표로 제시**하고 멈춘다. 어떤 이슈부터, 어떤 순서로 작업할지
사용자의 확인을 받는다. 임의로 작업을 시작하지 않는다 — 계획 승인 우선.

### 3. 작업 시작

승인된 첫 task에 대해:
- 해당 이슈 본문(`description`)을 근거로 삼아 실행 계획을 세운다.
- 프로젝트에 개발 규율(`CLAUDE.md`/`AGENTS.md`)이 있으면 그 순서·커밋 규칙을 따른다.
  (예: ktx-be는 "계획 승인 → 소단위 구현 → 커밋 승인" 사이클.)
- 착수했음을 팀이 알 수 있도록, 필요 시 해당 이슈에 진행 상태 라벨/코멘트를 남기는
  것을 사용자에게 제안한다(이 스킬은 자동으로 이슈를 수정하지 않는다).

## 보안 주의

- **토큰을 로그/출력/캐시/커밋에 절대 노출하지 않는다.** 스크립트는 토큰을 인자로
  받지 않고 환경변수 `GITLAB_TOKEN` 에서만 읽는다.
- host가 사내망(평문 HTTP)일 수 있다. 토큰이 HTTP로 나간다는 점을 사용자에게 1회 고지한다.

## 범위

- **읽기 전용 조회 + task 정리**가 이 스킬의 책임이다. 이슈 상태 변경(닫기·라벨링)은
  하지 않는다 — 필요하면 사용자에게 별도로 확인한다.
- tracker가 `github` 이면 현재 미지원. `gh issue list` 또는 GitHub REST API로 전환이
  필요함을 안내만 한다. 본 버전은 GitLab 우선.
