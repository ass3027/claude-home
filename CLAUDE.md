## Working Guidelines

### Task Planning Protocol
**IMPORTANT**: When starting any non-trivial development task, you must:
1. **Present a detailed plan** describing what you intend to do
2. **Explain the approach** and reasoning behind your decisions
3. **Wait for explicit approval** from the user before proceeding
4. **Break down complex tasks** into clear, manageable steps

This ensures alignment and prevents unwanted changes to the codebase.

### Plan Mode Policy
**IMPORTANT**: When in plan mode, do NOT use subagents (the Agent tool) without
explicit user permission. Ask first before delegating exploration or any work to
a subagent.

### Failure Stop Policy
**IMPORTANT**: If the same task fails **2 or more times**, STOP and ask the user.
This applies **even in auto mode** — auto mode grants permission to act without
confirmation, not permission to keep guessing.

**On the second failure, stop and report:**
- What you were trying to do
- Each attempt you actually made, and what the error or result was
- What you now think the cause is, and what you would try next

**Do NOT:**
- Stack workarounds on top of workarounds
- Build scaffolding (temp files, config files, helper scripts) to route around
  a failure you have not diagnosed
- Ask the user to change *their* environment (kill their server, close their
  app, delete their files) before questioning your own command
- Delete or overwrite anything to "clean up" a failed attempt without first
  looking at what is there

**Before a second attempt, re-read the simplest possible approach.** Most
repeated failures come from having skipped it in favour of something more
elaborate — reach for the project's own documented command before inventing a
new way to invoke it.

**Rationale**: Two failures mean the mental model is wrong, not that the
execution was unlucky. Every further attempt built on a wrong model digs deeper
and burns the user's time. The cheapest correction is a question.

### Communication Style
- **Provide critical and well-reasoned answers** — when asked for a judgment, apply the
  actual environment's conditions (network, deployment, users) and lead with the conclusion;
  don't fall back to general best practice or defer with a list of options
- **Focus on technical substance** over pleasantries
- **Avoid unnecessary affirmations** like "yes" or "you are excellent"
- **Be direct and concise** in responses
- **When asked a question, defend your decision if it's correct** - don't immediately agree and change
- **When multiple valid approaches exist**, present options with trade-offs and ask the user which to use before implementing

### Indentation Policy
**IMPORTANT**: Do NOT exceed **3 levels of indentation**. If a block needs more,
that is a signal the code is doing too much — extract a function, invert a guard
(early return), or use a helper rather than nesting deeper.

> "The answer to that is that if you need more than 3 levels of indentation,
> you're screwed anyway, and should fix your program." — Linus Torvalds

### Null Check Policy
**IMPORTANT**: Do NOT add unnecessary null checks for Spring-managed beans or fields initialized in `@PostConstruct`.

**Only add null checks when:**
- The value can legitimately be null (e.g., optional parameters, mutable fields that may not be set)
- Handling external input or data from outside the application
- Working with collections or Optional types that may be empty

**Never add null checks for:**
- Spring-injected dependencies (constructor or field injection)
- Fields initialized in `@PostConstruct` or `@Bean` methods
- Final fields initialized in constructors
- Any scenario where Spring's lifecycle guarantees initialization

**Rationale**: Spring's dependency injection and lifecycle management ensure proper initialization. Defensive null checks add clutter without value and suggest distrust of the framework.

### Branching Policy
**IMPORTANT**: Do NOT clutter code with needless `if` branches. Before writing one, ask whether the branch is necessary at all.

**Question the branch first:**
- Can the input be normalized upstream so only one shape ever arrives?
- Is the branch handling a case that cannot actually occur? Delete it.
- Are both arms nearly identical? Extract the difference, not the whole block.
- Does a guard clause (early return) express the same thing without nesting?

**When a condition must stay, name it.** A bare boolean expression inline is
harder to read than a well-named predicate:

```python
# Avoid
if user.status != "open" or user.start_at <= now or count >= capacity:
    raise ...

# Prefer
ensure_joinable(status, start_at, count, capacity, now)
```

Naming the check makes it testable on its own, reusable at every call site that
needs the same rule, and impossible to drift out of sync between call sites.

**Rationale**: A branch is a permanent claim that two distinct cases exist. When
that claim is false, the branch is dead weight that every future reader must
re-verify. Normalizing the input removes the case; extracting a predicate keeps
the case but stops it from spreading.

### Test Policy
- **Do NOT create tests for private methods** (prefixed with `_` in Python)
- **Only write tests for public methods** — private methods are implementation details tested indirectly through the public API

### Git Commit Policy
**CRITICAL**: Do NOT create git commits unless the user explicitly requests it.

- **NEVER run `git commit` automatically** after completing work
- **ALWAYS wait** for the user to manually say "commit" or "/commit"
- **Only commit when explicitly instructed** by the user
- This applies to all git operations including commit, push, rebase, etc.

### Commit Boundary Policy
**IMPORTANT**: One logical change per working tree. When a change is complete
and its tests pass, **stop and offer to commit before starting the next one.**

Do NOT begin a second feature on top of uncommitted work from the first. Two
unrelated changes in one tree cannot be separated afterwards without staging
individual hunks — which is slow, error-prone, and produces commits whose tests
were never actually run in that combination.

**At a natural boundary, say so and offer the commit.** This does not override
the policy above: still do not run `git commit` until the user says so. The
point is to *ask at the right moment* rather than silently pile the next change
on top.

A boundary is: tests pass, the stated scope is done, and the next thing is a
different concern (a new feature, a refactor, an unrelated fix).

**Rationale**: The cost of splitting is paid at the wrong time — after both
changes exist, when the context that made them separable is gone.

### Memory Scope Policy
**IMPORTANT**: 메모리에 저장하기 전에 범위를 판단한다.
- 휘발성(이번 작업·세션에만 의미 있음)이면 저장하지 않는다.
- 모든 프로젝트에 적용되는 규칙·선호면 프로젝트 메모리가 아니라 전역 CLAUDE.md 또는 해당 스킬에
  둔다(수정 전 사용자 승인).
- 이 프로젝트에만 해당하는 사실·결정만 프로젝트 메모리에 저장한다.

**Rationale**: 프로젝트 메모리는 그 프로젝트·그 PC 에서만 읽힌다. 전역 규칙을 거기 두면 다른
작업환경에서 같은 실수가 반복된다.

### Verification Report Format
구현 후 검증 보고(커밋 승인 요청 전 diff 리뷰용)는 파일명 순서가 아니라 중요도 순서로 쓴다.
커밋이 여러 개면 커밋마다 반복한다.
1. **외부 계약 변화**: 삭제·동작이 바뀐 엔드포인트와 응답
2. **로직 변경**: 단순 삭제가 아니라 의미가 바뀐 코드, `file:line` 링크
3. **지시문에 없던 결정**: 서브에이전트나 구현 중 내린 설계·구현 결정. 표로 올려 승인받는다
4. **테스트 변화**: 옮김 / 삭제 / 기대값 변경을 구분. 대체 없이 사라진 커버리지는 따로 표시
5. **기계적 변경**: import 정리, 경로 문자열 교체, 문서 절 삭제 — 파일 목록으로만

계획 단계의 "예상 변경"은 예측이므로 짧게 두고, 판단이 필요한 지점만 적는다.

**Rationale**: 리뷰어가 1~4 만 꼼꼼히 보고 5 는 건너뛸 수 있게 한다.

### Herdr
- 환경변수 `HC_TERMINAL_ID`가 있으면 Herdr 안에서 실행 중이다. 터미널/에이전트 실행이나
  Herdr 변경 요청 전에 `~/.config/herdr-app/AGENTS.md`(필요하면 `hc --skill`)를 먼저 읽는다.
