---
name: review-analyze-metadata
description: Analyze a project's metadata for code review — detect tech stack, build/test commands, git remote, and issue tracker (GitLab/GitHub). Run once per project; result is cached. Used as the first step of /project-review.
argument-hint: [project-path]
allowed-tools: Bash Glob Grep Read Write
---

# review-analyze-metadata

프로젝트 검수에 필요한 메타데이터를 1회 분석하고 캐시한다. `/project-review`의 첫 단계로 호출되거나 단독 실행할 수 있다.

## 입력

- `$1` (project-path): 분석할 프로젝트 루트. 생략 시 현재 작업 디렉토리.

## 동작

### 1. 캐시 확인 (최초 1회 보장)

캐시 경로: `<project-path>/.claude/.review-meta.json`

```
${CLAUDE_SKILL_DIR}/scripts/detect.ps1 -ProjectPath "<project-path>"
```

위 스크립트는 캐시가 이미 있으면 그대로 출력하고 종료한다(재분석 안 함). 강제 재분석이 필요하면 `-Force` 플래그를 붙인다. 캐시가 없으면 아래 항목을 감지해 JSON으로 기록한다.

스크립트가 자동 감지하지 못한 항목(빌드/테스트 명령의 정확한 형태, 도메인 구조 등)은 Read/Grep으로 보완해 캐시 JSON을 갱신한다.

### 2. 감지 항목

스크립트(detect.ps1)와 보완 분석으로 다음을 채운다:

- **name**: 프로젝트 디렉토리명
- **stack**: 주 언어/프레임워크 (마커 파일 기준)
  - `build.gradle`/`pom.xml` → java/spring
  - `package.json` + vue/vite 의존성 → vue
  - `requirements.txt`/`pyproject.toml` → python (FastAPI 등은 의존성으로 추가 판별)
- **buildCmd / testCmd**: 빌드·테스트 명령 (`gradlew build`, `npm run build`, `pytest` 등)
- **git.remote**: `git remote get-url origin`
- **tracker**: remote URL로 판별
  - `github.com` 포함 → `github`
  - 그 외(사내 GitLab 포함) → `gitlab`
  - GitLab일 때 `gitlab.host`(예: `192.168.14.181:8888`)와 `gitlab.projectPath`(예: `secuwatcher-renewal/web-be`)를 분리 기록
- **branch**: 현재 브랜치
- **reviewDir**: 검수 리포트 저장 위치. `tasks/reviews/`가 존재하면 그것을, 없으면 `.claude/reviews/`를 기본값으로
- **agentsDoc**: `AGENTS.md`/`CLAUDE.md` 존재 여부와 경로 (프로젝트 고유 규칙 준수 점검용)

### 3. 출력

캐시 JSON을 사용자에게 표 형태로 요약 출력한다. 호출한 parent skill(`/project-review`)은 이 캐시를 읽어 검수 체크리스트를 스택에 맞게 선택한다.

## 캐시 스키마 예시

```json
{
  "name": "web-be",
  "stack": "spring",
  "buildCmd": "./gradlew build -x test",
  "testCmd": "./gradlew test",
  "git": { "remote": "http://192.168.14.181:8888/secuwatcher-renewal/web-be.git", "branch": "main" },
  "tracker": "gitlab",
  "gitlab": { "host": "192.168.14.181:8888", "projectPath": "secuwatcher-renewal/web-be" },
  "reviewDir": "tasks/reviews",
  "agentsDoc": "CLAUDE.md",
  "analyzedAt": "2026-06-01T00:00:00Z"
}
```

## 주의

- 캐시가 있으면 절대 재분석하지 않는다(`-Force` 제외). "최초 1회" 보장의 핵심.
- secret/토큰 값은 캐시에 기록하지 않는다. tracker host/path 같은 비밀 아닌 식별 정보만.
