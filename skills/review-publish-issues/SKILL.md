---
name: review-publish-issues
description: Publish reviewed issue drafts to GitLab as issues via the REST API. Reads the drafts file produced by /review-organize-tasks, requires explicit user approval and a GITLAB_TOKEN env var, supports dry-run. Final step of /project-review. (GitHub support is a future extension.)
argument-hint: [project-path] [--dry-run]
allowed-tools: Bash Read
---

# review-publish-issues

검토·승인된 이슈 초안을 **GitLab 이슈로 발행**한다. `/project-review`의 마지막 단계. tracker가 `gitlab`인 경우를 우선 지원한다.

## 사전 조건 (반드시 확인)

1. **승인 게이트**: 초안 목록을 사용자가 검토하고 발행을 명시적으로 승인했는가? 승인 없이는 절대 발행하지 않는다.
2. **토큰**: `$env:GITLAB_TOKEN` 에 `api` scope의 Personal Access Token이 설정되어 있어야 한다.
   - 없으면 사용자에게 안내: GitLab → Edit profile → Access Tokens → scope `api` → 생성 후
     세션에서 `! $env:GITLAB_TOKEN="<token>"` 로 주입. (커밋되는 파일/.env에 넣지 말 것.)
3. **메타**: `<project-path>/.claude/.review-meta.json` 에서 `gitlab.host`, `gitlab.projectPath`, `tracker`를 읽는다.
4. **초안**: `<project-path>/.claude/review-issues-<YYYYMMDD>.md` 가 존재해야 한다.

## 동작

### 1. dry-run 우선

기본은 **dry-run으로 먼저 실행**해 무엇이 만들어질지 보여준다. 사용자가 확정하면 실제 발행한다.

**Python 스크립트로 발행한다** (`requests` 필요). PowerShell 5.1은 인코딩 함정
(인라인 한글 CP949, `-Body` 재인코딩, 응답 latin-1 디코딩)으로 한글이 깨지므로 사용하지 않는다.

```bash
# dry-run: 발행하지 않고 파싱 결과만 출력
python "${CLAUDE_SKILL_DIR}/scripts/gitlab_create_issue.py" \
  --project-path "<project-path>" \
  --drafts-file "<path-to-drafts.md>" \
  --dry-run

# 실제 발행
python "${CLAUDE_SKILL_DIR}/scripts/gitlab_create_issue.py" \
  --project-path "<project-path>" \
  --drafts-file "<path-to-drafts.md>"
```

스크립트는 초안 파일을 파싱(`## [severity][area] 제목` 블록 단위)해 각 항목을
GitLab Issues API(`POST /projects/:id/issues`)로 `requests`의 `json=` 으로 생성하고(UTF-8 자동),
생성된 이슈 URL을 출력한다. 메타·초안은 `utf-8-sig`로 읽어 BOM 유무 모두 처리.

### 2. 라벨 처리

- GitLab scoped label(`severity::critical` 등)을 그대로 `labels` 파라미터로 전달한다.
- 존재하지 않는 라벨은 이슈 생성 시 GitLab이 자동 생성한다(프로젝트 권한에 따라). 색상 지정이 필요하면 사전에 라벨을 만들어 둘 것 — 이 skill은 라벨 색상을 관리하지 않는다.

### 3. 멱등성 / 중복 방지

- 발행 후 초안 파일의 각 항목 헤더 옆에 생성된 이슈 번호를 주석으로 남기도록 안내한다(스크립트가 매핑 결과를 출력하므로 그것을 초안 파일에 반영).
- 재실행 시 이미 이슈 번호가 달린 항목은 건너뛰도록, 사용자에게 어떤 항목을 발행할지 확인한다.

## 보안 주의

- **토큰을 로그/출력/캐시/커밋에 절대 노출하지 않는다.** 스크립트는 토큰을 인자로 받지 않고 환경변수 `GITLAB_TOKEN` 에서만 읽는다.
- host는 사내망(예: `192.168.14.181:8888`)일 수 있다. HTTPS가 아니어도 사내 정책을 따르되, 토큰이 평문 HTTP로 나간다는 점을 사용자에게 1회 고지한다.

## 인코딩 / 발행 검증 (중요)

- 발행 후 **결과 검증은 GitLab 웹 UI로 한다.** PowerShell `Invoke-RestMethod`로 GET 하면 응답을 latin-1로 디코딩해 한글이 깨져 보여 **거짓 음성**을 낸다(서버는 정상인데 깨진 것으로 오판). Python 스크립트의 `[OK]` 출력 + 웹 UI 확인으로 충분.
- 발행은 Python `requests json=` 이므로 제목/본문이 UTF-8로 정확히 저장된다.

## GitHub (미래 확장)

tracker가 `github`이면 현재는 발행하지 않고, `gh issue create` 또는 GitHub REST API로 전환이 필요함을 안내만 한다. 본 버전은 GitLab 우선.
