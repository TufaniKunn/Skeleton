# Verify once, properly, then stop

Adapted from caveman's `verify-and-stop` skill (Apache-2.0) and ponytail's
"lazy code without its check is unfinished" rule (MIT).

Checking protects the output. It is never cut to save tokens. What is cut is
repeated, unfocused and unrelated checking.

## Order

1. Turn the request into acceptance conditions: what must be true.
2. Pick the smallest set of checks that proves them.
3. Run the focused check first (the one test file, the one page, the one
   command). Then the nearest wider gate (the module's tests, the build, lint).
4. Pipe long check output through `scripts/squeeze.py` or `tail`.
5. Failed: read the error, fix the cause, re-run the same check.
6. All passed: stop. No extra polish, cleanup or unrelated tests.

## What counts

- A check that ran after your last edit, with its real output.
- For a bug: the original failing case, now passing.
- For UI: the page or screen actually opened (or a screenshot), not only
  unit tests.
- For files you produced (PDF, image, video, document): opened and looked
  at, not only "the command exited 0".

Old results count only if nothing they cover changed since.

## Say it exactly

- **passed**: ran and passed.
- **failed**: ran and failed (quote the decisive line).
- **not run**: say why, and give the exact command for the user.
- **blocked**: say what is missing.

Never write "should work" or "verified" without the output.

## Other skills' checks come first

If another skill in use requires its own checks (frame-by-frame review,
visual audit, a test matrix), run all of them. SKELETON only removes the
narration around them and keeps their output short.
