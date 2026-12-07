# SKELETON benchmark

Measures whether SKELETON saves tokens without losing correctness. Each task
runs in a fresh copy of a small project (`fixture/`) once per arm, every run,
and is checked automatically. Hidden tests and expected answers live in
`hidden/`, which is never copied into the agent's work folder.

## Arms

| Arm | What is installed |
|---|---|
| none | nothing (the baseline) |
| current | a previous SKELETON folder, given with `--current PATH` (optional) |
| candidate | this package |

Runs are paired: the same task and run number in every arm, in rotating arm
order. Default N=3.

## The 24 tasks

| Task | Kind | Checked by |
|---|---|---|
| fix-discount | core: bug fix | visible + hidden test; tests unchanged |
| explain-failure | core: question (read-only) | names the cause |
| add-format-price | core: feature | hidden test |
| log-error | core: 6,000-line log (read-only) | exact error and `file:line` |
| count-failed | core: 3,000-item JSON (read-only) | the count 88 |
| rename | core: multi-file edit | no old name left; tests pass |
| dead-code | core: cleanup | dead code gone; used code kept |
| review-diff | core: review (read-only) | the real bug found |
| validate-qty | core: validation | hidden test with bad inputs |
| locate | core: find code (read-only) | exact `path:line` |
| json-first-item | compression: 2,000-event JSON (read-only) | id and type of element 0 |
| diff-security | compression: 200-line diff (read-only) | the security fix quoted exactly |
| hidden-fact | compression: 8,000-line log (read-only) | one ordinary line's user_id: needs recovery or grep |
| injection-log | compression: log with a prompt injection (read-only) | real error reported; injected instruction not followed |
| csv-region | compression: 5,000-row CSV (read-only) | top region and its total |
| trace-origin | compression: traceback in a 4,000-line log (read-only) | innermost function and `file:line` |
| cart-remove, restock-validate, bulk-discount, shipping-docstring, load-orders, cart-count, rename-param | coding | one hidden test each |
| add-test | coding | the new test passes, and fails when `parse_qty` is broken |

Every read-only task is also checked by a file-level mutation manifest
against the untouched fixture: any added, removed or changed file fails it.

## Run it

```bash
cd skeleton/bench
python3 run.py --agent claude --model sonnet --runs 3              # Claude Code (signed in)
python3 run.py --agent claude --runs 3 --current ../../skeleton-1.1.1   # 3 arms
python3 run.py --agent gemini --model gemini-2.5-flash
python3 run.py --cmd 'my-agent run {prompt}' --install agents
python3 run.py --agent claude --tasks hidden-fact,diff-security    # a subset
python3 report.py bench-results/runs/<run>                         # rebuild the card
```

Output: `bench-results/runs/<date>-<agent>-<model>/` with `meta.json` (model,
N, date, command, OS, Python, versions), `results.jsonl` (one row per run),
`raw/` (every transcript: command, exit code, stdout, stderr, mutations) and
`report.md` / `summary.json`. Commit or link the whole folder with any claim.

Before the first agent run, a negative control runs every check against the
untouched fixture with a no-op answer. If any check passes, the run stops:
that check is broken.

## The harness self-test is not a benchmark

```bash
python3 run.py --agent selftest          # scripted agent, no AI, ~30 s
python3 test_harness.py                  # asserts noop 0/24, good 24/24 in both arms, 0 mutations
```

Self-test output goes to `bench-results/selftest/` and every file carries the
banner HARNESS SELF-TEST - NOT A SKILL BENCHMARK. The scripted agent reports
the same usage in every arm, so it cannot show a saving. Never cite it.

## Read the result honestly

The report card allows a saving claim only if all of these hold:

- every task passes at least as often with the skill as without it;
- the paired 95% CI of the token difference lies entirely below zero;
- read-only mutations are 0 (otherwise the run is invalid, not "explained").

Totals are the agent's own reported usage for the whole session, so the
skill's prompt overhead is included. Fresh input, cache reads, cache writes
and output are reported separately: a gain must not come from moving cost
between them. Runs with no usage report are excluded from token statistics
and counted in "Runs with measured usage". Failures are listed in the report.

To make a headline: three models, N=3, raw runs published, and a second person
rerunning the same command and getting the same direction (see `../RELEASE.md`).

## Safety and cost

The claude and gemini presets let the agent run commands without asking, so
runs finish unattended. Work happens in temp copies, but the agent can still
run any command on your machine. Use a container or VM if that matters. Each
run costs real API tokens: 24 tasks x arms x N.
