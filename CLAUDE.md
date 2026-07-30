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

### Communication Style
- **Provide critical and well-reasoned answers**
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

### Test Policy
- **Do NOT create tests for private methods** (prefixed with `_` in Python)
- **Only write tests for public methods** — private methods are implementation details tested indirectly through the public API

### Git Commit Policy
**CRITICAL**: Do NOT create git commits unless the user explicitly requests it.

- **NEVER run `git commit` automatically** after completing work
- **ALWAYS wait** for the user to manually say "commit" or "/commit"
- **Only commit when explicitly instructed** by the user
- This applies to all git operations including commit, push, rebase, etc.
