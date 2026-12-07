#!/usr/bin/env python3
"""Estimate tokens of files, compare two versions, or enforce the prompt budget.

Uses tiktoken (cl100k_base) when installed; otherwise ~4 chars per token,
marked as an estimate. Use it to measure, never to guess a saving.

Usage:
  python3 tokens.py SKILL.md references/*.md
  python3 tokens.py --compare before.txt after.txt
  python3 tokens.py --budget            # SKILL.md <= 850; SKILL.md + any one reference <= 2000

The always-on prompt is paid on every turn, so its budget is a release gate:
--budget exits 1 when it is over, and CI runs it on every push.
"""
import argparse
import glob
import os
import sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_BUDGET = 850
COMMON_PATH_BUDGET = 2000

try:
    import tiktoken
    _enc = tiktoken.get_encoding("cl100k_base")
    METHOD = "tiktoken cl100k_base"

    def count(text):
        return len(_enc.encode(text))
except Exception:  # no tiktoken: fall back to a rough estimate
    METHOD = "estimate: chars/4"

    def count(text):
        return (len(text) + 3) // 4


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def budget(skill_dir=SKILL_DIR):
    """Return (ok, rows). rows: (label, tokens, limit)."""
    skill = count(read(os.path.join(skill_dir, "SKILL.md")))
    rows = [("SKILL.md", skill, SKILL_BUDGET)]
    for ref in sorted(glob.glob(os.path.join(skill_dir, "references", "*.md"))):
        rows.append((f"SKILL.md + references/{os.path.basename(ref)}", skill + count(read(ref)), COMMON_PATH_BUDGET))
    return all(n <= limit for _, n, limit in rows), rows


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to the old code page
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="*")
    p.add_argument("--compare", nargs=2, metavar=("BEFORE", "AFTER"))
    p.add_argument("--budget", action="store_true", help="enforce the always-on prompt budget")
    a = p.parse_args()
    if a.budget:
        ok, rows = budget()
        for label, n, limit in rows:
            print(f"{'OK  ' if n <= limit else 'OVER'} {n:>6} / {limit:<5} {label}")
        print(f"{'budget OK' if ok else 'budget EXCEEDED'}  [{METHOD}]")
        return 0 if ok else 1
    if a.compare:
        b, f = (count(read(x)) for x in a.compare)
        pct = (b - f) * 100 / b if b else 0.0
        print(f"before {b}  after {f}  saved {b - f} ({pct:.1f}%)  [{METHOD}]")
        return 0
    if not a.files:
        p.error("give files, --compare BEFORE AFTER, or --budget")
    total = 0
    for path in a.files:
        n = count(read(path))
        total += n
        print(f"{n:>8}  {path}")
    print(f"{total:>8}  total  [{METHOD}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
