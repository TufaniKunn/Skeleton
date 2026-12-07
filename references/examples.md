# Examples: same output, fewer tokens

## 1. A reply

**Wasteful (about 70 words):**
> Sure! I'd be happy to help you with that. I've taken a look at the code you
> shared, and it seems like the issue you're experiencing is most likely caused
> by the expiry check in the auth middleware. Basically, it uses `<` instead of
> `<=`. I'll go ahead and fix that for you now. Hope this helps!

**lite (about 20 words), same facts:**
> The expiry check in the auth middleware uses `<` instead of `<=`. Fixed in
> `auth.ts:42`. `npm test`: 41 passed.

## 2. A failing test run

**Wasteful:** run `npm test` and read 1,800 lines.

**Lean:**
```bash
npm test 2>&1 | python3 scripts/squeeze.py
```
You get the failing test names, the error lines, their stack traces and the
summary, framed with an ID. The answer needs a line that is not shown?
`python3 scripts/recover.py ID --grep FAIL` before answering, not a guess.

## 3. A big API response

**Wasteful:** print 4,000 lines of JSON.

**Lean:** `curl -s URL | python3 scripts/squeeze.py` prints a commented
preview (not valid JSON): structure, item count, key list, first and last
items, every item mentioning an error, each with its original type. Need one
field from all items? `jq '.items[].id'`. A script needs parseable JSON? Use
`--json-envelope`.

## 4. Changing one function

**Wasteful:** read the whole 900-line file, rewrite all of it, print it back.

**Lean:** `grep -n "function save" src/store.ts` → read lines 120-160 → edit
those lines → run that file's test.

## 5. Exploring a new repository

**Wasteful:** open 15 files one at a time.

**Lean, in one batch:** `ls`; read `README.md` and `package.json`;
`grep -rn "<feature word>" src | head -20`. Then open only the 2-3 files the
results point to.

## 6. Fixing an error

**Wasteful:** try fix A, run, try fix B, run, try fix C, run.

**Lean:** read the whole error, open the line it names, say the cause in one
sentence, make one fix, run the check once.

## 7. Building UI

**Wasteful:** a 400-line custom date picker component plus a package.

**Lean:** `<input type="date" required>` plus the server-side check. Same
feature, accessible by default, no dependency.

## 8. With another skill (for example an animation skill)

That skill says: check every frame before delivering. SKELETON does not skip
it. It cuts only the narration around it and keeps frame data out of
context: a script checks the frames and prints only the problems.

## Never "saved"

Anything on Rule 0's never-cut list in SKILL.md. Also: answering from a
compressed block when the needed line was omitted, and removing a test to
make code shorter.
