#!/usr/bin/env python3
"""Install SKELETON into a project with one command, then run the doctor.

  python3 <unzipped>/skeleton/scripts/install.py [--project DIR] [--host claude|agents] [--no-rules]

claude (default): copies the skill to .claude/skills/skeleton/, merges the hooks
  into .claude/settings.json (backup kept as settings.json.bak-skeleton), adds
  the /skeleton commands to .claude/commands/ and the always-on rules to CLAUDE.md.
  The hook command is chosen for this OS (python on Windows, python3 elsewhere)
  and probed; if it does not really start Python, the full path of the Python
  running this installer is written instead. No manual JSON edits.
agents: copies the skill to .agents/skills/skeleton/ and the rules to AGENTS.md
  (Codex, OpenCode, Antigravity and other AGENTS.md hosts; no hooks).
Running it again updates the copy and replaces the old SKELETON hooks; other
hooks and settings are kept.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SKILL, "hooks"))
from check_install import probe  # noqa: E402

SKIP = shutil.ignore_patterns("bench", "bench-results", "__pycache__", ".skeleton", ".git", ".github", "*.pyc")
MARK = "<!-- skeleton:rules -->"


def copy_skill(dest):
    if os.path.abspath(dest) == os.path.abspath(SKILL):
        return "already in place"
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    shutil.copytree(SKILL, dest, ignore=SKIP)
    return f"copied to {dest}"


def add_rules(src, dest):
    with open(src, encoding="utf-8") as f:
        rules = f.read()
    if os.path.exists(dest):
        with open(dest, encoding="utf-8") as f:
            have = f.read()
        if MARK in have:
            have = have.split(MARK)[0].rstrip() + "\n"
        with open(dest, "w", encoding="utf-8") as f:
            f.write(have.rstrip() + "\n\n" + MARK + "\n" + rules)
        return f"merged into {dest}"
    with open(dest, "w", encoding="utf-8") as f:
        f.write(MARK + "\n" + rules)
    return f"wrote {dest}"


def merge_hooks(project):
    template = "claude-settings.windows.json" if os.name == "nt" else "claude-settings.json"
    with open(os.path.join(SKILL, "hooks", template), encoding="utf-8") as f:
        ours = json.load(f)["hooks"]
    exe = "python" if os.name == "nt" else "python3"
    ok, _ = probe(exe)
    if not ok:
        exe = sys.executable  # a full path that is known to work on this machine
    for groups in ours.values():
        for g in groups:
            for h in g["hooks"]:
                h["command"] = exe
    path = os.path.join(project, ".claude", "settings.json")
    cfg = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
        shutil.copy(path, path + ".bak-skeleton")
    hooks = cfg.setdefault("hooks", {})
    for event, groups in list(hooks.items()):  # drop old SKELETON hooks, keep everything else
        kept = []
        for g in groups:
            g["hooks"] = [h for h in g.get("hooks", []) if not any("skeleton_hook.py" in x for x in
                                                                  (h.get("args") or []) + [h.get("command", "")])]
            if g["hooks"]:
                kept.append(g)
        hooks[event] = kept
    for event, groups in ours.items():
        hooks.setdefault(event, []).extend(groups)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    return f"hooks merged into {path} (command: {exe}, from {template})"


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", default=os.getcwd())
    p.add_argument("--host", choices=["claude", "agents"], default="claude")
    p.add_argument("--no-rules", action="store_true", help="do not touch CLAUDE.md / AGENTS.md")
    a = p.parse_args()
    project = os.path.abspath(a.project)
    if a.host == "claude":
        dest = os.path.join(project, ".claude", "skills", "skeleton")
        print("skill:", copy_skill(dest))
        print("hooks:", merge_hooks(project))
        cmd_dir = os.path.join(project, ".claude", "commands")
        os.makedirs(cmd_dir, exist_ok=True)
        for n in os.listdir(os.path.join(SKILL, "commands", "claude")):
            shutil.copy(os.path.join(SKILL, "commands", "claude", n), os.path.join(cmd_dir, n))
        print(f"commands: copied to {cmd_dir}")
        if not a.no_rules:
            print("rules:", add_rules(os.path.join(SKILL, "adapters", "CLAUDE.md"), os.path.join(project, "CLAUDE.md")))
    else:
        dest = os.path.join(project, ".agents", "skills", "skeleton")
        print("skill:", copy_skill(dest))
        if not a.no_rules:
            print("rules:", add_rules(os.path.join(SKILL, "adapters", "AGENTS.md"), os.path.join(project, "AGENTS.md")))
    print("\nskeleton doctor:", flush=True)
    r = subprocess.run([sys.executable, os.path.join(dest, "scripts", "doctor.py"), "--project", project])
    if a.host == "claude" and r.returncode == 0:
        print("Restart Claude Code to load the hooks.")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
