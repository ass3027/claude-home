# Commit

Create focused conventional commits from the current changes.

**Do not commit until the user has approved the plan below.** The global Git
Commit Policy stands: no commit happens without an explicit request, and this
command being invoked is that request only for the commits the user approves.

## 1. Read the changes

1. `git status --short` — every changed file, staged and not.
2. `git diff` and `git diff --staged` — what actually changed.
3. `git diff --check` — whitespace errors, before staging anything.
4. `git branch --show-current` and `git log --oneline -3` — where this lands.

If the working tree is clean, say so and stop.

## 2. Group by concern

Sort the files by what they are *for*, not where they live:

| Type | For |
|---|---|
| `feat` | new behaviour |
| `fix` | a defect corrected |
| `refactor` | structure changed, behaviour identical |
| `test` | tests added or changed |
| `docs` | documentation, comments, specs |
| `chore` | config, dependencies, build |
| `style` | formatting only |

Changes spanning several concerns become several commits.

**When concerns cannot be separated, say so rather than forcing it.** Two
concerns in one file — a fixture rewritten while the feature that needed it
went in — cannot be split without staging hunks, which produces commits whose
tests never ran in that combination. In that case make one commit and let its
message name the passenger and why it rode along.

## 3. Present the plan and wait

List each planned commit: type, scope, subject, and the files it takes. Then
stop and wait for approval. Do not stage anything yet.

## 4. Commit, one group at a time

For each approved group:

1. `git add <the specific files>` — never `git add -A` when the plan has more
   than one commit.
2. `git status --short` — confirm only that group is staged.
3. Write the message to a file and commit with `git commit -F <file>`.
   Heredocs and `-m` both mangle multi-line Korean and backticks on this
   machine; a file does not. Put the file in the scratchpad, not the repo.
4. `git log -1 --format=%B` — read back what was actually recorded. A mangled
   subject line is fixable with `--amend` before a push and not after.

## 5. Report

`git log --oneline -5`, then per commit: SHA, subject, files, and whether the
working tree is now clean.

**State plainly whether tests ran.** If they did, give the numbers. If they did
not, say that — never let a summary imply a green suite that was never run.

Pushing is `/push`. This command does not push.

## Message format

```
type(scope): what changed, under 72 chars, lowercase, no trailing period

Why the change was needed and what it does about it. Prose over bullets when
the reasoning matters; bullets when the change is a list of independent edits.
Explain the reasoning a reader cannot recover from the diff.

Co-Authored-By: <the model this session was told to attribute to>
```

The trailer is whatever the session's own attribution guidance names, not a
value copied from here — pinning a model version in a template is how these
drift. Match what `git log` already shows in the repository if the two ever
disagree, and say something.

## This workspace

`D:/project/tag2now` is not a repository — `tag2now-BE` and `tag2now-FE` are,
and they are separate. A change spanning both is **two commits**, one in each,
each verified on its own. Never leave one committed and the other not without
saying so.
