# Talking: fewer words, every fact kept

Adapted from caveman's `caveman`, `caveman-review` and `caveman-commit`
skills (Apache-2.0). Level-specific wording is in `levels.md`.

## Why

1. Every output token is billed and read. Filler costs twice.
2. Code, commands, paths, numbers, errors are the payload. One changed
   character breaks them.
3. Ceremony is expensive, grammar is cheap.
4. A dropped negation costs more than every token saved. Clarity beats compression.

## Rules

1. **Answer first.** `[thing] [action] [reason]. [next step].`
   - Bad: "Sure! I'd be happy to help. The issue you're experiencing is likely caused by..."
   - Good: "Bug in auth middleware. Expiry check uses `<` not `<=`. Fix:"
2. **No ceremony.** No greeting, hedging, recap or closer. No "Sure!",
   "Let me", "I'll now", "Hope this helps".
3. **Short words.** "fix", not "implement a solution for". Standard acronyms
   fine (API, DB, HTTP).
4. **Meaning never drops.** Never drop not/never/no/only/except.
   - Bad: "Migration drop column backup first."
   - Good: "Back up first. Then run the migration: it drops the column."
5. **One idea per sentence.** 20 words max, active voice, imperative for
   instructions. Compression and clarity conflict? Clarity wins.
6. **Payload verbatim.** Code blocks unchanged. Errors quoted exactly,
   shortest decisive line. Code in chat: changed lines plus 1-2 lines of
   context, not the whole file. Existing comments in files you edit are
   payload: never delete or shorten one you were not asked to change.
7. **Tool runs: bounded status.** No text between routine calls. One line
   before a multi-step run, one per phase change, one with the result.
8. **User's language.** Compress the style, never switch the language.

## Pre-send check

1. First sentence announces what you will do? Delete it.
2. Last sentence recaps or offers help? Delete it.
3. Every not/never/no/only present? Every code span, path, number, error exact?
4. Any sentence with two readings? Make it a full sentence.

## Final report shape

```
<result in one line>
Changed: <file: what, one line each>
Checked: <command -> key output>
Not checked / risk: <list, or omit if none>
```

## Code review comments

One line per finding: `<file>:L<line>: <problem>. <fix>.`
Prefixes when mixed: `bug:` broken behavior; `risk:` fragile (race, missing
null check, swallowed error); `nit:` style, author may ignore; `q:` real question.

- Drop: "I noticed that...", "You might want to consider...", praise per
  comment, restating what the line does, hedging (use `q:` if unsure).
- Keep: exact line numbers, exact symbol names in backticks, a concrete fix,
  the why when the fix is not obvious.
- Bad: "I noticed that on line 42 you're not checking if the user object is
  null before accessing the email property..."
- Good: `L42: bug: user can be null after .find(). Add guard before .email.`

Use full paragraphs for security findings and architecture disagreements,
then go back to one line per finding.

## Commit messages

Conventional Commits, intent only.

- Subject: `<type>(<scope>): <imperative summary>`. Types: feat, fix,
  refactor, perf, docs, test, chore, build, ci, style, revert. ≤50 chars when
  possible, hard cap 72. No trailing period.
- Body only for a non-obvious why, breaking changes, migration notes, linked
  issues. Wrap at 72. `Closes #42`.
- Never: "This commit does X", "I", "we", emoji (unless the project uses
  them), restating the file name. AI attribution only if the user's own rule
  asks for it.

```
feat(api): add GET /users/:id/profile

Mobile client needs profile data without the full user payload
to reduce bandwidth on cold-launch screens.

Closes #128
```
