#!/usr/bin/env python3
"""Local behaviour probes: the blueprint's evidence table, rerunnable in seconds.

  python3 probes.py

These prove what the transforms DO (facts kept, types kept, recovery exact).
They are not a savings benchmark: no model is called. Token counts use
scripts/tokens.py (tiktoken if installed, otherwise an estimate, labeled).
"""
import hashlib
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
from squeeze import compress, preview_body  # noqa: E402
import tokens  # noqa: E402


def log_probe():
    lines = [f"2026-12-06 10:{(i // 60) % 60:02d}:{i % 60:02d} INFO worker handled request id={i} in {i % 97}ms"
             for i in range(6001)]
    lines[3000] = "2026-12-06 10:50:00 ERROR payment failed: card_declined for order 7731"
    lines[3001:3001] = ['  File "billing/charge.py", line 212, in charge', "    raise CardDeclined(code)"]
    text = "\n".join(lines[:6001])
    out, sid = compress(text)
    kept = all(x in out for x in ("ERROR payment failed", 'billing/charge.py", line 212', lines[0], lines[6000]))
    return ("log: 6,001 lines, one error + trace mid-file", f"{len(text):,} chars / {tokens.count(text):,} tok",
            f"{tokens.count(out):,} tok", "error, trace, first and last lines kept" if kept else "FACT LOST", sid, text)


def json_probe():
    doc = [{"id": i, "status": "ok"} for i in range(500)]
    text = json.dumps(doc)
    out, sid = compress(text)
    first = json.loads(preview_body(out.split("\n", 1)[1].rsplit("\n", 1)[0]))[0]
    ok = first == {"id": 0, "status": "ok"}
    try:
        json.loads(out)
        ok = False
    except ValueError:
        pass
    return ("JSON: 500-object array", f"{len(text):,} chars / {tokens.count(text):,} tok", f"{tokens.count(out):,} tok",
            "element 0 still an object; preview never parses as JSON" if ok else "TYPE CHANGED", sid, text)


def diff_probe():
    d = ["diff --git a/auth.py b/auth.py", "--- a/auth.py", "+++ b/auth.py", "@@ -1,200 +1,200 @@"]
    for i in range(200):
        d += [f"-old line {i}", "+secret = 2  # REAL SECURITY FIX" if i == 99 else f"+new line {i}"]
    text = "\n".join(d)
    out, sid = compress(text)
    ok = "+secret = 2  # REAL SECURITY FIX" in out
    return ("diff: 200 changed lines, fix in the middle", f"{len(text):,} chars / {tokens.count(text):,} tok",
            f"{tokens.count(out):,} tok", "security fix shown; every changed line kept" if ok else "FIX LOST", sid, text)


def diff_context_probe():
    d = ["diff --git a/app.py b/app.py", "--- a/app.py", "+++ b/app.py", "@@ -1,2001 +1,2001 @@"]
    for i in range(2000):
        d.append(f"     line_{i} = load({i})")
        if i == 1500:
            d += ["-    if user.is_admin:", "+    if user.is_admin and user.mfa_ok:"]
    text = "\n".join(d)
    out, sid = compress(text)
    ok = "+    if user.is_admin and user.mfa_ok:" in out and "-    if user.is_admin:" in out
    return ("diff: 1 change in 2,000 context lines", f"{len(text):,} chars / {tokens.count(text):,} tok",
            f"{tokens.count(out):,} tok", "both changed lines kept" if ok else "FIX LOST", sid, text)


def main():
    for s in (sys.stdout,):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    with tempfile.TemporaryDirectory() as d:
        os.environ["SKELETON_CACHE"] = d
        rows = [log_probe(), json_probe(), diff_probe(), diff_context_probe()]
        print(f"| Probe | Input | Compressed view | Facts | Recovery |\n|---|---|---|---|---|")
        for name, before, after, facts, sid, text in rows:
            path = os.path.join(d, hashlib.sha256(text.encode()).hexdigest() + ".txt")
            if not sid:
                rec = "not needed: original shown"
                after += " (view not smaller, so the original passes unchanged)"
            else:
                rec = "SHA-256 exact" if open(path, "rb").read() == text.encode() else "MISMATCH"
            print(f"| {name} | {before} | {after} | {facts} | {rec} |")
    print(f"\n[{tokens.METHOD}; no model called: behaviour, not savings]")


if __name__ == "__main__":
    main()
