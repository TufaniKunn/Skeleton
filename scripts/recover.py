#!/usr/bin/env python3
"""Get back the full output that squeeze.py or the SKELETON hook shrank.

Usage:
  python3 recover.py ID                    whole original
  python3 recover.py ID --lines 120-180    a line range (1-based, inclusive)
  python3 recover.py ID --grep "timeout"   matching lines with line numbers
  python3 recover.py ID --verify           recompute SHA-256; exit 0 only if it matches the ID
  python3 recover.py ID --out FILE         write the exact stored bytes to FILE
  python3 recover.py --list                stored IDs with age and size, newest first
  python3 recover.py --purge               delete every cached original

IDs are the first 16 hex digits of the original's SHA-256. Looks in
$SKELETON_CACHE, then ./.skeleton/cache, then ~/.skeleton/cache.
"""
import argparse
import hashlib
import os
import re
import sys
import time


def dirs():
    out = [os.environ.get("SKELETON_CACHE"), os.path.join(os.getcwd(), ".skeleton", "cache"),
           os.path.join(os.path.expanduser("~"), ".skeleton", "cache")]
    seen, res = set(), []
    for d in out:
        if d and os.path.isdir(d) and os.path.abspath(d) not in seen:
            seen.add(os.path.abspath(d))
            res.append(d)
    return res


def find(sid):
    if not re.fullmatch(r"[0-9a-f]{8,64}", sid):
        return None  # IDs are hex; refuse anything that could be a path
    for d in dirs():
        for name in sorted(os.listdir(d)):
            if name.startswith(sid) and name.endswith(".txt") and ".tmp-" not in name:
                return os.path.join(d, name)
    return None


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def age(seconds):
    if seconds < 3600:
        return f"{seconds / 60:.0f}m"
    if seconds < 86400:
        return f"{seconds / 3600:.1f}h"
    return f"{seconds / 86400:.1f}d"


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to the old code page
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("id", nargs="?")
    p.add_argument("--lines", help="A-B, 1-based inclusive")
    p.add_argument("--grep", help="regex; prints matching lines with numbers")
    p.add_argument("--verify", action="store_true", help="check the stored bytes still hash to the ID")
    p.add_argument("--out", help="write the exact original bytes to this file")
    p.add_argument("--list", action="store_true")
    p.add_argument("--purge", action="store_true")
    a = p.parse_args()
    if a.list or a.purge:
        files = [os.path.join(d, n) for d in dirs() for n in os.listdir(d) if n.endswith(".txt")]
        if a.purge:
            for f in files:
                os.remove(f)
            print(f"purged {len(files)} cached originals")
            return 0
        now = time.time()
        total = 0
        print(f"{'ID':<17} {'age':>6} {'size':>9}  first line")
        for f in sorted(files, key=os.path.getmtime, reverse=True):
            size = os.path.getsize(f)
            total += size
            with open(f, encoding="utf-8", errors="replace") as fh:
                first = fh.readline().strip()[:60]
            print(f"{os.path.basename(f)[:16]:<17} {age(now - os.path.getmtime(f)):>6} {human(size):>9}  {first}")
        print(f"{len(files)} files, {human(total)} in {', '.join(dirs()) or 'no cache folders'}")
        return 0
    if not a.id:
        p.error("give an ID, or --list")
    path = find(a.id)
    if not path:
        print(f"not found: {a.id} (looked in: {', '.join(dirs()) or 'no cache folders'}). "
              "It may have expired (7-day TTL) or never been stored (secret-like output is never stored).")
        return 1
    with open(path, "rb") as f:
        data = f.read()
    if a.verify:
        h = hashlib.sha256(data).hexdigest()
        ok = h.startswith(a.id) and os.path.basename(path)[:-4] == h
        print(f"{'OK' if ok else 'MISMATCH'} sha256={h} bytes={len(data)}")
        return 0 if ok else 2
    if a.out:
        with open(a.out, "wb") as f:
            f.write(data)
        print(f"wrote {len(data)} bytes to {a.out}")
        return 0
    lines = data.decode("utf-8", "replace").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if a.lines:
        m = re.fullmatch(r"(\d+)-(\d+)", a.lines)
        if not m:
            p.error("--lines must look like 120-180")
        lo, hi = int(m.group(1)), int(m.group(2))
        for i in range(max(lo, 1), min(hi, len(lines)) + 1):
            print(f"{i}: {lines[i - 1]}")
    elif a.grep:
        rx = re.compile(a.grep)
        for i, ln in enumerate(lines, 1):
            if rx.search(ln):
                print(f"{i}: {ln}")
    else:
        sys.stdout.write(data.decode("utf-8", "replace"))
        if not data.endswith(b"\n"):
            sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
