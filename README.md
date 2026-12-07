# SKELETON

A skill that makes AI coding agents spend fewer tokens while delivering the
same final output. One skill, no proxy, no API key: Markdown plus small
standard-library Python scripts. It combines the best parts of three projects:

<img width="1280" height="640" alt="banner" src="https://github.com/user-attachments/assets/972b36ba-3402-4f96-82da-e152fb210d54" />



| From | Area | What SKELETON takes |
|---|---|---|
| caveman | Talking | Reply levels, no filler, review and commit formats, memory-file compression, persistent mode with status/off, published negative results |
| ponytail | Working | Smallest complete change, native-first, review/audit/debt commands, paired benchmark with hidden checks |
| headroom | Reading | Shrink logs, JSON and diffs; hash-keyed recovery; content routing; protect recent output |

The top rule: saving tokens never lowers quality. The second: every shrunk
output can be restored exactly, and nothing in this README is a number you
cannot rerun.

## Benchmark card

**No real-model benchmark has been published for 2.0 yet.** This package
claims no savings percentage. The harness is ready; the run is not done.

| What exists | Status |
|---|---|
| Paired benchmark: 24 tasks, arms none / current / candidate, N=3, hidden checks, raw transcripts, bootstrap 95% CI | built (`bench/`) |
| Harness self-test (`bench/run.py --agent selftest`) | passes 24/24 in both arms, 0 read-only mutations. **Not evidence of savings**: the selftest agent reports identical usage in every arm, and its results are written to `bench-results/selftest/` under the banner HARNESS SELF-TEST - NOT A SKILL BENCHMARK |
| Negative control (no-op agent) | fails 24/24, as it must |
| A real-model run with raw transcripts | **not yet run** |
| A second person reproducing it | **not yet done** |

When a run exists, its card goes here in this form, with a link to its raw
folder: `24 fixture tasks · model X · N=3 paired runs · candidate vs none ·
pass a/24 vs b/24 · median total tokens [a] vs [b] · paired change x% (95% CI)
· recovery n/n · read-only mutations 0 · raw runs: <path>`. Produce it with
`python3 bench/run.py --agent claude --model <model> --runs 3`.

## What the transforms do (local probes, no model)

`python3 bench/probes.py` (Windows 11, Python 3.14.9, tiktoken cl100k_base):

| Probe | Input | View | Facts | Recovery |
|---|---|---|---|---|
| log: 6,001 lines, one error + trace mid-file | 148,996 tok | ~338 tok | error, trace, first and last lines kept | SHA-256 exact |
| JSON: 500-object array | 6,002 tok | ~274 tok | element 0 still an object; the preview never parses as JSON | SHA-256 exact |
| diff: 200 changed lines, security fix in the middle | 2,234 tok | 2,234 tok | the original passes unchanged: the view would not be smaller | not needed |
| diff: 1 change in 2,000 context lines | 20,051 tok | ~268 tok | both changed lines kept | SHA-256 exact |

<img width="1280" height="640" alt="before-after" src="https://github.com/user-attachments/assets/da5b2129-0ddb-4c1f-b9cf-36406e4a9538" />

These prove behaviour, not savings. View sizes move by a token or two with
the install path, because each frame names the recover command. A short task
can still cost more with the skill than without it: the always-on prompt is
paid every turn (752 tokens for `SKILL.md`, measured with
`python3 scripts/tokens.py --budget`).

## The same-output contract

1. **Types survive.** JSON objects stay objects and arrays stay arrays. The
   default JSON view is a commented preview that is deliberately not valid
   JSON; `--json-envelope` gives valid JSON with a declared `_skeleton` header.
2. **Every removed byte is recoverable.** Each shrunk output is stored under its
   SHA-256 first; `recover.py ID --verify` rechecks the hash. No store, no
   compression.
3. **Unique facts are never dropped silently.** Errors, warnings, stack frames
   and summaries stay; every changed diff line of a shown file stays, or the
   whole file is declared omitted with its line range.
4. **The task result is equivalent.** Measured by the benchmark: the skill arm
   must pass every task at least as often as the no-skill arm, with zero
   read-only mutations.

Every view is checked against its invariant before it is printed; a failed or
impossible check prints the original instead. Compressed blocks are framed as
untrusted tool output, with terminal control sequences stripped.

## What this does not do

- It does not prove a token saving with any model yet (see the card).
- Automatic shrinking only works in Claude Code (PostToolUse hook). Other hosts
  rely on the agent piping output through `squeeze.py` itself.
- Log views drop ordinary lines (for example one INFO line among 8,000). The
  rule is to recover before answering; the `hidden-fact` benchmark task
  measures whether agents actually do.
- "Protect recent" cannot un-shrink an earlier output: a hook only sees the
  newest one. It is implemented as: an identical output to one of the last two
  shrunk ones comes back in full.
- Secret detection is a pattern list. It skips storing what it recognises; it
  is not a data-loss-prevention tool.
- On Windows, POSIX file modes do not apply; the cache relies on your user
  profile's permissions.
- Stored originals use LF line endings (CRLF is normalised before hashing).

## Negative results

- 1.1.1 on Windows 11 (reproduced before this release): `scripts/test_squeeze.py`
  failed at line 129 (CRLF changed the ID); `bench/run.py --agent selftest`
  scored 7/10 in both arms because the runner rewrote a file the read-only
  checks hash; its committed `9,600 → 6,300` token pair was hard-coded in the
  selftest agent, not measured.
- 2.0 development: a diff made only of changed lines produced a view larger
  than the input; such views are now skipped. The property suite caught a
  4-item array declared as thinned while all items were kept; fixed.

  <img width="1280" height="640" alt="how-it-works" src="https://github.com/user-attachments/assets/2191fc33-883f-40e7-9e7b-b22c904a487f" />

## Files

```
skeleton/
├── SKILL.md                  main rules (752 tokens, budget 850, loaded every task)
├── references/               opened only when needed (SKILL.md + any one <= 2,000 tokens)
├── scripts/
│   ├── squeeze.py            shrink logs, JSON, diffs, search, CSV, HTML; store; frame; verify
│   ├── recover.py            restore by ID: --lines, --grep, --verify, --out, --list, --purge
│   ├── tokens.py             count tokens, compare, --budget gate
│   ├── doctor.py             one-command health check
│   ├── install.py            one-command install (Claude Code or AGENTS.md hosts)
│   ├── compress_check.py     backup / validate / restore compressed memory files
│   ├── test_squeeze.py       self-test
│   ├── test_properties.py    property tests: 1,000 random JSON docs, random diffs, recovery
│   ├── headroom_vendor/      2 files copied from headroom
│   └── caveman_vendor/       validator copied from caveman
├── hooks/                    Claude Code hooks, settings (Mac/Linux + Windows), check_install.py, self-test
├── bench/                    24-task paired benchmark, report.py, probes.py, harness self-test
├── commands/                 /skeleton commands for Claude Code, Cursor and Gemini CLI
├── adapters/                 always-on rule files per tool
├── .github/workflows/ci.yml  tests on Ubuntu, Windows, macOS x Python 3.10-3.13
├── INSTALL.md  CHANGELOG.md  RELEASE.md  LICENSE (Apache-2.0)  NOTICE  licenses/
```

## Quick use

```bash
python3 skeleton/scripts/install.py --project .      # Windows: python
npm test 2>&1 | python3 skeleton/scripts/squeeze.py
python3 skeleton/scripts/recover.py <ID> --grep FAIL
python3 skeleton/scripts/doctor.py
```

## Honesty rule

No number appears in this package without a command that reproduces it. A
percentage either links to a raw benchmark run or is labeled synthetic.
Failures are published with the results, not removed from them.
