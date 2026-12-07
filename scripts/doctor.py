#!/usr/bin/env python3
"""skeleton doctor: one command that says whether this install is healthy.

  python3 <skill>/scripts/doctor.py [--project DIR] [--fix]

Checks: Python version; skill files; the always-on token budget; the hook
interpreter really starts (not just found on PATH); the settings file fits this
OS and every hook answers; cache permissions, size, file count and age; and a
live store -> compress -> recover -> SHA-256 round trip. --fix prunes an
over-budget or expired cache. Exit 0 only when every check is OK.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(SKILL, "hooks"))

REQUIRED = ["SKILL.md", "scripts/squeeze.py", "scripts/recover.py", "scripts/tokens.py",
            "hooks/skeleton_hook.py", "hooks/check_install.py", "hooks/claude-settings.json",
            "hooks/claude-settings.windows.json"]


class Report:
    def __init__(self):
        self.bad = 0

    def line(self, status, name, detail):
        if status == "FAIL":
            self.bad += 1
        print(f"{status:<4} {name}: {detail}")


def check_python(r):
    v = sys.version_info
    ok = v >= (3, 10)
    r.line("OK" if ok else "FAIL", "python", f"{sys.executable} {v.major}.{v.minor}.{v.micro}"
           + ("" if ok else " (needs 3.10 or newer)"))


def check_files(r):
    missing = [f for f in REQUIRED if not os.path.isfile(os.path.join(SKILL, f))]
    r.line("FAIL" if missing else "OK", "skill files", f"missing {missing}" if missing else f"all present in {SKILL}")


def check_budget(r):
    import tokens
    ok, rows = tokens.budget(SKILL)
    worst = max(rows[1:], key=lambda x: x[1]) if len(rows) > 1 else rows[0]
    r.line("OK" if ok else "FAIL", "token budget",
           f"SKILL.md {rows[0][1]}/{rows[0][2]}; worst common path {worst[1]}/{worst[2]} ({worst[0]}) [{tokens.METHOD}]")


def check_hooks(r, project):
    from check_install import probe
    settings = os.path.join(project, ".claude", "settings.json")
    if not os.path.isfile(settings):
        r.line("INFO", "hooks", f"no {settings}; hooks not installed (optional; scripts/install.py adds them)")
        return
    try:
        cfg = json.load(open(settings, encoding="utf-8"))
    except ValueError as e:
        r.line("FAIL", "hooks", f"{settings} is not valid JSON: {e}")
        return
    cmds = {h.get("command") for g in (cfg.get("hooks") or {}).values() for grp in g for h in grp.get("hooks", [])
            if any("skeleton_hook.py" in x for x in (h.get("args") or []))}
    if not cmds:
        r.line("INFO", "hooks", f"{settings} has no SKELETON hooks")
        return
    for exe in sorted(cmds):
        ok, detail = probe(exe)
        r.line("OK" if ok else "FAIL", "hook interpreter", f"'{exe}' -> {detail}")
    if os.name == "nt" and "python3" in cmds:
        r.line("WARN", "settings", "Windows with command 'python3': often the Store placeholder; "
                                   "use claude-settings.windows.json or scripts/install.py")
    p = subprocess.run([sys.executable, os.path.join(SKILL, "hooks", "check_install.py"), "--settings", settings,
                        "--project", project], capture_output=True, text=True, encoding="utf-8", errors="replace")
    r.line("OK" if p.returncode == 0 else "FAIL", "hooks answer",
           (p.stdout.strip().splitlines() or ["no output"])[-1])


def check_cache(r, project, fix):
    import squeeze
    d = os.environ.get("SKELETON_CACHE") or os.path.join(project, ".skeleton", "cache")
    if not os.path.isdir(d):
        r.line("OK", "cache", f"{d} does not exist yet (created on first use, 0700)")
        return
    ttl, max_bytes, max_files = squeeze.cache_limits()
    files = [os.path.join(d, n) for n in os.listdir(d) if n.endswith(".txt")]
    size = sum(os.path.getsize(f) for f in files)
    expired = [f for f in files if time.time() - os.path.getmtime(f) > ttl]
    over = len(files) > max_files or size > max_bytes
    if (expired or over) and fix:
        squeeze.prune_cache(d)
        files = [os.path.join(d, n) for n in os.listdir(d) if n.endswith(".txt")]
        size = sum(os.path.getsize(f) for f in files)
        expired, over = [], False
    status = "WARN" if (expired or over) else "OK"
    r.line(status, "cache budget", f"{len(files)}/{max_files} files, {size / 1048576:.1f}/{max_bytes / 1048576:.0f} MB, "
           f"{len(expired)} past the {ttl / 86400:.0f}-day TTL" + (" (run doctor --fix)" if status == "WARN" else ""))
    if os.name == "posix":
        loose = [f for f in files if os.stat(f).st_mode & 0o077] + ([d] if os.stat(d).st_mode & 0o077 else [])
        r.line("FAIL" if loose else "OK", "cache permissions",
               f"{len(loose)} entries readable by others (want 0700 dir, 0600 files)" if loose else "0700 / 0600")
    else:
        r.line("INFO", "cache permissions", "POSIX modes do not apply on Windows; the folder inherits your "
                                            "profile's ACL (keep projects inside your user folder)")
    leaked = []
    for f in files:
        with open(f, encoding="utf-8", errors="replace") as fh:
            if squeeze.looks_secret(fh.read()):
                leaked.append(os.path.basename(f)[:16])
    r.line("FAIL" if leaked else "OK", "cache secrets",
           f"secret-like content in {leaked} (recover.py --purge)" if leaked else "no secret-like content stored")


def check_roundtrip(r):
    import squeeze
    old = os.environ.get("SKELETON_CACHE")
    with tempfile.TemporaryDirectory() as d:
        os.environ["SKELETON_CACHE"] = d
        try:
            text = "\n".join(f"INFO row {i}" for i in range(500)) + "\nERROR doctor probe"
            out, sid = squeeze.compress(text)
            p = subprocess.run([sys.executable, os.path.join(HERE, "recover.py"), sid, "--verify"],
                               capture_output=True, text=True, env=dict(os.environ))
            ok = bool(sid) and "ERROR doctor probe" in out and p.returncode == 0
            r.line("OK" if ok else "FAIL", "round trip", f"compress -> recover --verify: {p.stdout.strip()[:60]}")
        finally:
            if old is None:
                os.environ.pop("SKELETON_CACHE", None)
            else:
                os.environ["SKELETON_CACHE"] = old


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", default=os.getcwd())
    p.add_argument("--fix", action="store_true", help="prune an expired or over-budget cache")
    a = p.parse_args()
    project = os.path.abspath(a.project)
    r = Report()
    check_python(r)
    check_files(r)
    check_budget(r)
    check_hooks(r, project)
    check_cache(r, project, a.fix)
    check_roundtrip(r)
    print("all checks OK" if not r.bad else f"{r.bad} check(s) failed")
    return 1 if r.bad else 0


if __name__ == "__main__":
    sys.exit(main())
