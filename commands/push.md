# Push

Push a branch to its remote and report the outcome so the destination is
unmistakable.

This command does not create commits. If there is nothing to push, or the
changes are still uncommitted, say so and stop — `/commit` first.

## 1. Preflight

1. `git status -sb` — the branch, its upstream, and how far ahead it is.
2. `git log --oneline @{u}..` — exactly which commits would go. If this is
   empty, there is nothing to push.
3. `git remote get-url <remote>` — then **strip any user info, password, or
   token from the URL before showing it.** Identify the host (GitHub, GitLab,
   self-hosted) from the sanitized form.
4. State the source branch and the destination remote/branch before pushing.
   Ask if either is ambiguous.

**Read back the commits about to go public.** `git log -1 --format=%B` on each
— a mangled subject or a stray heredoc marker is fixable with `--amend` now and
not after the push.

Never force push, `--mirror`, or push tags or all branches unless the user asks
for that specific thing. A rejected push is a reason to look, not to force.

## 2. Push

1. `cd` into the repository first. **`git -C <path>` is blocked here** — the
   permission classifier refuses it — so change directory and run plain `git`.
2. `git push <remote> <branch>`.
3. Git's exit status and output are the truth. A failed push is never reported
   as anything else.
4. On failure, leave the local branch alone and give the Git error plus one
   concrete next step.

## 3. Report

Outside a code block, so it is scannable. `✓` success, `⚠` warning, `✗`
failure, `—` not applicable.

## Push complete · pushed

| Item | Result |
|---|---|
| Remote | `<host> · <remote name>` |
| Target | `<local branch> → <remote branch>` |
| Range | `<old>..<new>` |
| Commits | `<count>` |
| Result | `✓ succeeded` |
| Worktree | `clean` or `uncommitted changes remain` |

On failure use `## Push failed` and replace the result row with the error and
the corrective action. Never print credentials, tokens, or unrelated untracked
filenames.

## This workspace

`tag2now-BE` and `tag2now-FE` are separate repositories that deploy
independently. Pushing one does not carry the other — when a change spans both,
push both and report both, or say explicitly which one is still local.

**A `master` push does not deploy.** `deploy.yml` fires on a `v*` tag only.
Say so in the report rather than leaving the user to wonder whether production
just moved.
