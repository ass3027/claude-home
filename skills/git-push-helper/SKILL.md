---
name: git-push-helper
description: Safely push a Git branch and present a compact, highly visible result report. Use whenever the user asks to push, publish, upload, or send commits to a Git remote, especially when they want a clear GitLab, GitHub, or self-hosted Git push summary.
---

# Git Push Helper

Pushes change a shared remote, so make the destination and outcome explicit. This skill owns push preflight,
execution, verification, and the visual report; it does not create commits.

## 1. Preflight

1. Inspect `git status --short`, the current branch, configured upstream, and intended remote.
2. Obtain the push URL and remove user information, passwords, access tokens, and query credentials before
   showing it to the user.
3. Identify the host as GitLab, GitHub, or self-hosted Git from the sanitized URL.
4. State the exact source branch and destination remote/branch before pushing. If it is ambiguous, ask the user.
5. Do not use force push, `--mirror`, tags, or all branches unless the user explicitly requests each action.

## 2. Push and Verify

1. Run `git push <remote> <branch>` only after the user explicitly requests the push.
2. Treat Git's exit status and output as the source of truth; never report a failed push as successful.
3. On success, capture the pushed range when Git supplies it and the current `HEAD` SHA.
4. On failure, preserve the local branch and report the relevant Git error with one concise next action.

## 3. Report Format

Return this Markdown report after every push attempt. Keep it out of a code block so the outcome is scannable.
Use `✓` for success, `⚠` for a non-blocking warning, `✗` for failure, and `—` when not applicable.

## Push complete · pushed

| Item | Result |
|---|---|
| Remote | `<GitLab/GitHub/self-hosted Git> · <remote name>` |
| Target | `<local branch> → <remote branch>` |
| Commit | `<short SHA> · subject` |
| Range | `<pushed range or —>` |
| Result | `✓ succeeded` |
| URL | `<sanitized push URL>` |
| Worktree | `<clean or pre-existing uncommitted changes remain>` |

For a failed push, use `## Push failed` and replace the result row with the concise Git error and corrective
action. Do not expose credentials, tokens, or unrelated untracked file names in either report.
