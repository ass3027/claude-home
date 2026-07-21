# claude-home

Claude Code의 사용자 레벨 설정(`~/.claude`)을 여러 디바이스에서 공유하기 위한 저장소입니다.

`.gitignore`가 화이트리스트 방식으로 구성되어 있어 아래 항목만 추적됩니다:

- `CLAUDE.md` — 전역 지침
- `settings.json` — 권한, 모델, 훅 등 설정
- `commands/` — 커스텀 슬래시 커맨드
- `skills/` — 커스텀 스킬
- `agents/` — 커스텀 서브에이전트 정의
- `hooks/` — 훅 스크립트 (예: `english-teacher.sh`)

`.credentials.json`, `history.jsonl`, `projects/`, `sessions/` 등 인증 정보나 세션/대화 기록은 추적하지 않습니다.

## 다른 기기에서 세팅하기

기존 `~/.claude` 폴더에는 이미 다른 로컬 파일들(세션, 캐시 등)이 있으므로 `git clone`으로 덮어쓰지 않고, 기존 폴더 안에서 저장소를 연결합니다.

```bash
cd ~/.claude
git init
git remote add origin https://github.com/ass3027/claude-home.git
git fetch origin
git checkout -b main --track origin/main
```

체크아웃 시 로컬에 동일한 이름의 파일(예: 기존 `settings.json`)이 있으면 git이 충돌을 알려줍니다 — 필요시 백업 후 진행하세요.

## 설정 변경 후 반영

```bash
cd ~/.claude
git add -A
git commit -m "설명"
git push
```
