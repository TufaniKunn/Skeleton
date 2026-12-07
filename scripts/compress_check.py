#!/usr/bin/env python3
"""Back up a prose file before compressing it, then check the compressed
version kept every payload item (code blocks, inline code, URLs, paths,
numbers, headings, bullets). Uses caveman's validator unchanged.

Step 1, before editing:   python3 compress_check.py backup NOTES.md
Step 2, after editing:    python3 compress_check.py check NOTES.md
Undo:                     python3 compress_check.py restore NOTES.md

Backups go to .skeleton/backups/ in the current folder, never beside the
source file, so skill loaders do not pick them up as live files.
Exit code 0 = valid, 1 = payload lost (fix it or restore).
"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from caveman_vendor.validate import validate  # noqa: E402
from tokens import METHOD, count  # noqa: E402

REFUSE = (".env", "credential", "secret", ".netrc", "id_rsa", ".pem", ".key")


def backup_path(src):
    safe = str(src.resolve()).strip("/\\").replace(":", "").replace("/", "__").replace("\\", "__")
    return Path(".skeleton/backups") / (safe + ".original")


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")  # Windows pipes default to the old code page
        except (AttributeError, ValueError):
            pass
    if len(sys.argv) != 3 or sys.argv[1] not in ("backup", "check", "restore"):
        print(__doc__)
        return 2
    cmd, src = sys.argv[1], Path(sys.argv[2])
    if any(r in src.name.lower() for r in REFUSE):
        print(f"refused: {src.name} looks like a secrets file")
        return 2
    bak = backup_path(src)
    if cmd == "backup":
        bak.parent.mkdir(parents=True, exist_ok=True)
        if bak.exists():
            print(f"backup already exists, kept: {bak}")
        else:
            shutil.copy2(src, bak)
            print(f"backup: {bak}")
        return 0
    if not bak.exists():
        print(f"no backup at {bak}; run 'backup' first")
        return 2
    if cmd == "restore":
        shutil.copy2(bak, src)
        print(f"restored {src} from {bak}")
        return 0
    res = validate(bak, src)
    before, after = count(bak.read_text(encoding="utf-8")), count(src.read_text(encoding="utf-8"))
    pct = (before - after) * 100 / before if before else 0.0
    print(f"tokens: {before} -> {after} ({pct:.1f}% saved) [{METHOD}]")
    for e in res.errors:
        print(f"ERROR: {e}")
    for w in res.warnings:
        print(f"warning: {w}")
    print("VALID" if res.is_valid else "INVALID: fix the errors above, or run 'restore'")
    return 0 if res.is_valid else 1


if __name__ == "__main__":
    sys.exit(main())
