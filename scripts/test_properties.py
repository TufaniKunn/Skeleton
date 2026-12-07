"""Property tests for the same-output contract (blueprint gates: Types, Facts, Recovery).
Run from this folder: python3 test_properties.py [--seed N] [--n 1000]

  Types     1,000 random JSON documents: every kept element keeps its original type and
            value; the preview never parses as JSON; the envelope always does.
  Facts     random unified diffs: every changed line is present, or its file is declared
            omitted; a declared-omitted file shows none of its own hunks partially.
  Recovery  random outputs: store, compress, recover, compare SHA-256 with the original.
"""
import argparse
import hashlib
import json
import os
import random
import string
import subprocess
import sys
import tempfile

from squeeze import (check_plan, compress, json_envelope, json_preview, plan_data, plan_json, preview_body,
                     same_typed, squeeze_text, store, verify_view)

HERE = os.path.dirname(os.path.abspath(__file__))


def rand_scalar(r):
    k = r.random()
    if k < 0.2:
        return r.randint(-10**6, 10**6)
    if k < 0.35:
        return r.choice([0.0, 1.0, -2.5, r.uniform(-1e6, 1e6)])
    if k < 0.45:
        return r.choice([True, False])
    if k < 0.5:
        return None
    if k < 0.55:
        return "".join(r.choice(string.ascii_letters + " -_/\u00e9\u2014") for _ in range(r.randint(201, 400)))
    words = ["ok", "error", "id", "x", "failed", "1", "true", "null", "[array: 3 items]", "// note", "\"q\""]
    return " ".join(r.choice(words) for _ in range(r.randint(0, 4)))


def rand_json(r, depth=0):
    k = r.random()
    if depth > 3 or k < 0.3:
        return rand_scalar(r)
    if k < 0.65:
        n = r.choice([0, 1, 2, 3, 4, 5, 10, 40, 120] if depth == 0 else [0, 1, 2, 3, 4, 5, 8])
        return [rand_json(r, depth + 1) for _ in range(n)]
    keys = [r.choice(["id", "status", "msg", "a b", "\u00fc", "items", "data", "n", "_skeleton"]) + str(i)
            for i in range(r.randint(0, 6))]
    return {k2: rand_json(r, depth + 1) for k2 in keys}


def check_types(r, n):
    bad = 0
    for i in range(n):
        doc = rand_json(r)
        cuts = {"omitted": [], "truncated": []}
        node = plan_json(doc, cuts)
        assert check_plan(doc, node), f"doc {i}: a kept element changed"
        expect = plan_data(node)
        prev = json_preview(doc)
        try:
            json.loads(prev)
            bad += 1
            raise AssertionError(f"doc {i}: preview parsed as JSON")
        except ValueError:
            pass
        assert same_typed(json.loads(preview_body(prev)), expect), f"doc {i}: preview data differs"
        env = json.loads(json_envelope(doc, sid="0" * 16))
        assert same_typed(env["data"], expect), f"doc {i}: envelope data differs"
        for o in env["_skeleton"]["omitted"]:
            assert len(o["kept"]) < o["total"]
    return n


def rand_diff(r):
    lines, files = [], r.randint(1, 4)
    for f in range(files):
        name = f"src/m{f}_{r.randint(0, 999)}.py"
        lines += [f"diff --git a/{name} b/{name}", f"--- a/{name}", f"+++ b/{name}"]
        start = 1
        for _ in range(r.randint(1, 4)):
            body, old, new = [], 0, 0
            for _ in range(r.choice([3, 20, 80, 200, 600])):
                k = r.random()
                text = r.choice(["x = 1", "-- sql comment", "++i;", "return y", "", "# note", "  pass"])
                tag = f" {r.randint(0, 10**6)}"
                if k < 0.6:
                    body.append(" " + text + tag)
                    old += 1
                    new += 1
                elif k < 0.8:
                    body.append("-" + text + tag)
                    old += 1
                else:
                    body.append("+" + text + tag)
                    new += 1
            lines.append(f"@@ -{start},{old} +{start},{new} @@ def f():")
            lines += body
            start += old + 5
    return lines


def check_diffs(r, n):
    from squeeze import parse_diff, diff_path, changed_rows
    omitted_seen = 0
    for i in range(n):
        lines = rand_diff(r)
        out, kind = squeeze_text("\n".join(lines), kind="diff")
        ok, why = verify_view("\n".join(lines), out, "diff")
        assert ok, f"diff {i}: {why}"
        have = set(out.splitlines())
        for f in parse_diff(lines):
            rows = changed_rows(f)
            if f"[omitted file: {diff_path(f)} " in out:
                omitted_seen += 1
                continue
            assert all(x in have for x in rows), f"diff {i}: changed line lost in {diff_path(f)}"
    return omitted_seen


def check_recovery(r, n):
    rec = [sys.executable, os.path.join(HERE, "recover.py")]
    with tempfile.TemporaryDirectory() as d:
        os.environ["SKELETON_CACHE"] = d
        env = dict(os.environ)
        for i in range(n):
            kind = r.choice(["log", "json", "diff"])
            if kind == "log":
                text = "\n".join(f"INFO {r.randint(0, 9)} \u00e9 row {j}" for j in range(r.randint(150, 900)))
            elif kind == "json":
                text = json.dumps([rand_json(r, 2) for _ in range(r.randint(50, 200))])
            else:
                text = "\n".join(rand_diff(r))
            out, sid = compress(text)
            if sid is None:
                assert out.startswith(text.rstrip("\n")), f"output {i}: not stored, so must be the original"
                continue
            assert f"id={sid}" in out or f'"id": "{sid}"' in out
            path = os.path.join(d, hashlib.sha256(text.encode()).hexdigest() + ".txt")
            assert open(path, "rb").read() == text.encode(), f"output {i}: stored bytes differ"
            if i % 10 == 0:  # the CLI path too (slower)
                p = subprocess.run(rec + [sid, "--verify"], capture_output=True, text=True, env=env)
                assert p.returncode == 0, p.stdout
        del os.environ["SKELETON_CACHE"]
    return n


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=20261206)
    p.add_argument("--n", type=int, default=1000, help="random JSON documents")
    a = p.parse_args()
    r = random.Random(a.seed)
    t = check_types(r, a.n)
    om = check_diffs(r, 300)
    rc = check_recovery(r, 100)
    print(f"properties passed: types {t} docs, facts 300 diffs ({om} files declared omitted), "
          f"recovery {rc} outputs (seed {a.seed})")


if __name__ == "__main__":
    main()
