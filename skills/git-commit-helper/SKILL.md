---
name: git-commit-helper
description: Create focused conventional Git commits from current changes. Use whenever the user asks to commit or prepare a commit; keep push execution and push reporting in git-push-helper.
---

# Git Commit Helper

## Instructions

### Step 1: Analyze Changes
1. Run `git status` to see all changed files
2. Run `git diff --staged` and `git diff` to understand the changes
3. Run `git diff --check` before staging to catch whitespace errors.
4. **Categorize each file** by its logical purpose (feature, fix, refactor, test, config, etc.)

### Step 2: Plan Commits
**CRITICAL: Never create a single commit with mixed concerns.**

Group files by logical purpose:
| Category | Examples |
|----------|----------|
| **feat** | New functionality, new files for features |
| **fix** | Bug fixes, error corrections |
| **refactor** | Code restructuring without behavior change |
| **test** | Test additions, test modifications |
| **docs** | Documentation, README, comments |
| **chore** | Config files, dependencies, build scripts |
| **style** | Formatting, whitespace |

If changes span multiple categories → **create multiple commits**.

### Step 3: Present Commit Plan and Get Approval
**CRITICAL: NEVER commit without explicit user approval.**

Before creating any commits, present the full commit plan to the user:
1. List each planned commit with its type, scope, message, and files
2. Wait for the user to explicitly approve before proceeding
3. If the user requests changes to the plan, adjust accordingly

### Step 4: Create Commits (One at a Time)

For each logical group:
1. **Stage only files for that group**: `git add <specific-files>`
2. **Verify staged files**: `git status` (ensure only related files are staged)
3. **Commit with appropriate message**
4. **Repeat** for next group

### Step 5: Verify
Run `git log --oneline -5` to confirm commits are properly separated.

After every successful commit, report the SHA, subject, changed-file summary, verification result, and working-tree
state. State whether tests or linters ran; do not imply that they did. For any requested push, hand off remote
selection, push verification, and the user-facing push report to `git-push-helper`.

---

## Commit Message Format

```
type(scope): brief description (under 72 chars)

- Detailed bullet point 1
- Detailed bullet point 2

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
```

## Conventional Commit Types

- **feat**: New feature
- **fix**: Bug fix
- **refactor**: Code restructuring without changing functionality
- **style**: Formatting, white-space changes
- **docs**: Documentation changes
- **test**: Adding or updating tests
- **chore**: Maintenance tasks (gitignore, dependencies, etc.)
- **perf**: Performance improvements

## Format Rules

1. **First line**: `type(scope): description`
   - Keep under 72 characters
   - Use lowercase
   - No period at end
   - Present tense

2. **Body**:
   - Blank line after first line
   - Use bullet points (-)
   - Explain WHAT changed and WHY

3. **Footer**:
   - Always include Co-Authored-By line

## Example: Splitting Mixed Changes

**Scenario**: You have changes that include:
- A bug fix in MessageController
- Test fixes in ChatServiceTest
- Removed trivial tests in ValueObjectsTest
- Added guidelines to CLAUDE.md

**Correct approach** - Create 2 commits:

**Commit 1 (fix):**
```bash
git add src/main/kotlin/.../MessageController.kt src/test/.../ChatServiceTest.kt
git commit -m "fix: resolve compilation and test failures

- Fix nullable SSE id in MessageController
- Fix mock setup in ChatServiceTest

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
```

**Commit 2 (refactor):**
```bash
git add CLAUDE.md src/test/.../ValueObjectsTest.kt
git commit -m "refactor: remove trivial tests and add guidelines

- Remove tests verifying language features
- Add test value guidelines to CLAUDE.md

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
```

**Wrong approach** - Single commit mixing fix + refactor:
```bash
git add .
git commit -m "fix and refactor: various changes"  # DON'T DO THIS
```
