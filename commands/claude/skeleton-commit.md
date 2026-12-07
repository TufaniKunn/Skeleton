---
description: "Write a short Conventional Commits message for the staged changes"
argument-hint: "[extra context]"
---

Write a commit message for the staged changes (git diff --cached; nothing staged: say so and stop). Extra context from the user: $ARGUMENTS. Read the diff with --stat first, then the hunks you need. Conventional Commits: '<type>(<scope>): <imperative summary>', types feat, fix, refactor, perf, docs, test, chore, build, ci, style, revert; 50 characters when possible, hard cap 72, no trailing period, match the project's existing style (check git log --oneline -10). Body only for a non-obvious why, breaking change, migration note or linked issue; wrap at 72; bullets with '-'. Never: 'This commit', 'I', 'we', emoji unless the project uses them, restating file names the scope already says. Add AI attribution only if the user's own rules require it. Output only the message in a code block. Do not run git commit unless the user asked.
