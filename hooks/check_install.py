#!/usr/bin/env python3
"""Check that the SKELETON hooks work on this machine, the way Claude Code runs them.

Run from your project folder (the one that holds .claude/):
  python3 .claude/skills/skeleton/hooks/check_install.py
  python  .claude\\skills\\skeleton\\hooks\\check_install.py        (Windows)

It reads .claude/settings.json (or the file you name with --settings), runs each
SKELETON hook with the exact command and arguments listed there, and reports
whether it started and answered correctly. Nothing is changed except the
.skeleton/ state folder, which the hooks create anyway.

An executable on PATH is not proof of a working interpreter: on Windows,
'python3' is often the Microsoft Store placeholder (exit 9009). Every command is
probed with  -c "import sys"  before it is trusted.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

SAMPLE = {
    "session": {"hook_event_name": "SessionStart", "source": "startup"},
    "prompt": {"hook_event_name": "UserPromptSubmit", "prompt": "/skeleton"},
    "post": {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": "npm test"},
             "tool_response": {"stdout": "\n".join(f"ok {i}" for i in range(400)) + "\nFAIL: boom",
                               "stderr": "", "interrupted": False, "isImage": False}},
}
EXPECT = {"session": "additionalContext", "prompt": "additionalContext", "post": "updatedToolOutput"}
STORE_HINT = ("This is the Windows Store placeholder, not Python. Use hooks/claude-settings.windows.json "
              "(command: python), or run scripts/install.py, which writes a command that works.")


def probe(exe):
    """(ok, detail): does this command really start Python 3?"""
    path = shutil.which(exe) or (exe if os.path.isfile(exe) else None)
    if not path:
        return False, f"'{exe}' is not on PATH"
    try:
        r = subprocess.run([path, "-c", "import sys; print(sys.version_info[0])"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError) as e:
        return False, f"'{exe}' could not start: {e}"
    if r.returncode == 0 and r.stdout.strip() == "3":
        return True, path
    detail = f"'{exe}' ({path}) exits {r.returncode}"
    if r.returncode in (9009, 49) or "Microsoft Store" in (r.stderr + r.stdout) or "WindowsApps" in path:
        detail += ". " + STORE_HINT
    return False, detail


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--settings", default=os.path.join(".claude", "settings.json"))
    p.add_argument("--project", default=os.getcwd())
    a = p.parse_args()
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    project = os.path.abspath(a.project)
    try:
        with open(a.settings, encoding="utf-8") as f:
            settings = json.load(f)
    except (OSError, ValueError) as e:
        print(f"FAIL cannot read {a.settings}: {e}")
        return 1
    found, bad = 0, 0
    for event, groups in (settings.get("hooks") or {}).items():
        for g in groups:
            for h in g.get("hooks", []):
                args = h.get("args") or []
                if not any("skeleton_hook.py" in x for x in args + [h.get("command", "")]):
                    continue
                found += 1
                if not args:
                    print(f"WARN {event}: shell form ({h.get('command')}); this checker only runs exec form")
                    continue
                exe = h["command"]
                argv = [x.replace("${CLAUDE_PROJECT_DIR}", project) for x in args]
                kind = argv[-1]
                ok, detail = probe(exe)
                if not ok:
                    print(f"FAIL {event}: {detail}")
                    bad += 1
                    continue
                if not os.path.isfile(argv[0]):
                    print(f"FAIL {event}: hook file not found: {argv[0]}")
                    bad += 1
                    continue
                env = dict(os.environ, CLAUDE_PROJECT_DIR=project)
                r = subprocess.run([detail] + argv, input=json.dumps(dict(SAMPLE[kind], cwd=project)),
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
                                   timeout=60)
                try:
                    out = json.loads(r.stdout)["hookSpecificOutput"]
                    ok = r.returncode == 0 and EXPECT[kind] in out
                except (ValueError, KeyError, TypeError):
                    ok = False
                if ok:
                    print(f"OK   {event}: {exe} runs the hook and it answers")
                else:
                    bad += 1
                    msg = (r.stderr or r.stdout).strip().splitlines()[:2]
                    print(f"FAIL {event}: exit {r.returncode}: {' / '.join(msg) or 'no output'}")
    if not found:
        print(f"FAIL no SKELETON hooks in {a.settings}. Run scripts/install.py, or merge hooks/claude-settings.json.")
        return 1
    print("All SKELETON hooks work." if not bad else f"{bad} hook(s) failed; see above.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
