# Release gates

No score or savings claim until every gate is green. No new compressor,
level, host adapter, GUI or proxy until gates 1-4 are green and the
benchmark has been rerun by someone else.

Status for 2.0.0, checked on Windows 11 / Python 3.14.9:

| # | Gate | Command | Status |
|---|---|---|---|
| 1 | Selftest moved and labeled; read-only tasks pass in both arms | `cd bench && python3 test_harness.py` | green (24/24 both arms, 0 mutations; noop 0/24) |
| 2 | JSON and diff property tests; recovery hash 100% | `cd scripts && python3 test_squeeze.py && python3 test_properties.py` | green (1,000 JSON docs, 300 diffs, 100 recoveries) |
| 3 | `SKILL.md` <= 850 tokens; common path <= 2,000 | `python3 scripts/tokens.py --budget` (with tiktoken) | green (752; worst 1,726) |
| 4 | Both test suites green on clean Windows, macOS and Linux | `.github/workflows/ci.yml` | Windows green locally; macOS and Linux wait for the first CI run |
| 5 | Doctor all green after a one-command install | `python3 scripts/install.py` in an empty project | green on Windows |
| 6 | 24-task real-model benchmark with raw runs and CIs | `cd bench && python3 run.py --agent claude --runs 3` | **not run** |
| 7 | A second person reruns it and gets the same direction | same command, another machine | **not done** |
| 8 | Every number in README links to a run or is labeled | review | green (no savings number is claimed) |

## Release checklist

1. All gates above: run the commands, paste the output into the release notes.
2. One rule changed per release; the paired benchmark must show it did not
   lower any task's pass rate.
3. Update the README card only from a `report.md` whose raw folder is
   published with it.
4. Publish the failures and negative results with the numbers.
