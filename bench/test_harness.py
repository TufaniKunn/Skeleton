"""Self-test for the benchmark harness (not a benchmark). Run from this folder:
  python3 test_harness.py           (Windows: python test_harness.py)

Checks:
  1. report arithmetic on a fixed fixture (the old 9,000/600 vs 6,000/300 pair lives
     ONLY here, as an assertion, never in a result a reader could cite);
  2. the fixture matches its generator, and the fixture tree is never modified by a run;
  3. the negative control: a no-op agent fails all 24 checks;
  4. the scripted 'good' agent passes all 24 in both arms with zero read-only mutations
     (so every check is passable and read-only tasks pass against the untouched fixture);
  5. selftest output cannot be written outside a 'selftest' folder.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
sys.path.insert(0, HERE)
import report  # noqa: E402
from tasks import FIXTURE, TASKS, files_of  # noqa: E402


def run(args, **kw):
    return subprocess.run([PY] + args, cwd=HERE, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", **kw)


# 1. arithmetic on a known fixture
with tempfile.TemporaryDirectory() as d:
    meta = {"selftest": True, "date": "x", "command": "fixture", "agent": "fixture", "model": "none", "runs": 1,
            "arms": ["none", "candidate"], "tasks": ["a", "b"], "candidate_version": "t", "python": "3",
            "os": "t", "negative_control": "passed"}
    rows = []
    for t in ("a", "b"):
        for arm, (i, o) in (("none", (9000, 600)), ("candidate", (6000, 300))):
            rows.append({"task": t, "kind": "core", "readonly": False, "arm": arm, "run": 1, "passed": True,
                         "note": "ok", "input_tokens": i, "cache_read_tokens": 0, "cache_write_tokens": 0,
                         "output_tokens": o, "total_tokens": i + o, "cost_usd": 0.0, "seconds": 1,
                         "measured": True, "mutations": [], "recovery_verified": 1, "recovery_stored": 1,
                         "raw": "raw/x"})
    json.dump(meta, open(os.path.join(d, "meta.json"), "w"))
    with open(os.path.join(d, "results.jsonl"), "w") as f:
        f.write("\n".join(json.dumps(r) for r in rows))
    s = report.summarize(*report.load(d))
    p = s["paired"]["candidate"]
    assert p["median_diff"] == -3300 and abs(p["median_change"] - (6300 / 9600 - 1)) < 1e-9, p
    assert p["lower_and_ci_excludes_zero"] and p["no_task_regression"]
    text = report.render(s, d)
    assert text.startswith("# " + report.BANNER) and "-34.4%" in text

# 2. fixture is reproducible and untouched
assert run(["make_fixture.py", "--check"]).returncode == 0, "fixture differs from make_fixture.py"
before = files_of(FIXTURE)

with tempfile.TemporaryDirectory() as d:
    # 5. selftest output outside a selftest folder is refused
    bad = run(["run.py", "--agent", "selftest", "--runs", "1", "--tasks", "locate", "--out", os.path.join(d, "runs", "x")])
    assert bad.returncode != 0 and "selftest" in bad.stderr, bad.stderr

    # 3 + 4. noop fails everything; good passes everything in both arms, read-only untouched
    for agent, expect in (("selftest-noop", 0), ("selftest", len(TASKS))):
        out = os.path.join(d, "selftest", agent)
        r = run(["run.py", "--agent", agent, "--runs", "1", "--out", out], timeout=1800)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        assert "HARNESS SELF-TEST - NOT A SKILL BENCHMARK" in r.stdout
        s = json.load(open(os.path.join(out, "summary.json"), encoding="utf-8"))
        for arm in ("none", "candidate"):
            a = s["arms"][arm]
            assert a["passed"] == expect, (agent, arm, a["passed"], expect)
            assert a["readonly_mutations"] == 0, (agent, arm)
        assert s["paired"]["candidate"]["median_change"] == 0, "a selftest must never show a saving"
        rep = open(os.path.join(out, "report.md"), encoding="utf-8").read()
        assert rep.startswith("# HARNESS SELF-TEST") and len(os.listdir(os.path.join(out, "raw"))) == 2 * len(TASKS)

assert files_of(FIXTURE) == before, "a run modified the fixture"
print(f"all harness tests passed ({len(TASKS)} tasks; noop 0/{len(TASKS)}, good {len(TASKS)}/{len(TASKS)} in both arms)")
