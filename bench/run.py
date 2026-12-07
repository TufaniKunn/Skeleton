#!/usr/bin/env python3
"""SKELETON benchmark: paired runs of 24 tasks across arms, with automatic checks.

Arms (run on the same task, in rotating order, every run):
  none       no skill installed (the baseline)
  current    a previous SKELETON version, from --current PATH (optional)
  candidate  this package

Each run copies bench/fixture to a fresh temp folder; skill arms install the
skill there the way a user would. The fixture is never modified: a temporary
python3 shim (python3.cmd on Windows) on PATH runs sys.executable, so prompts
can say python3 on every OS. After each run the folder is compared file by file
with the fixture; a read-only task with any mutation fails, and the report
counts mutations per arm.

Before any agent run, a no-op negative control runs every check against an
untouched fixture; if a no-op passes any check, the benchmark stops.

Examples:
  python3 run.py --agent claude --model sonnet --runs 3
  python3 run.py --agent claude --runs 3 --current ../old/skeleton    # 3 arms
  python3 run.py --agent gemini --model gemini-2.5-flash
  python3 run.py --cmd 'my-agent --print {prompt}' --install agents
  python3 run.py --agent selftest      # HARNESS SELF-TEST, no AI; never a benchmark

Output: bench-results/runs/<date>-<agent>-<model>/ with meta.json, results.jsonl,
raw/ (every transcript) and report.md (made by report.py). Self-tests go to
bench-results/selftest/ instead and are labeled as such everywhere.

SAFETY: the claude and gemini presets let the agent run commands without asking
(needed for unattended runs). They run in a temp copy of the fixture, but the
agent can still run any command on your machine. Use a container or VM if that
matters to you.
"""
import argparse
import datetime
import hashlib
import json
import os
import platform
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from tasks import FIXTURE, TASKS, mutations  # noqa: E402

SELFTEST_BANNER = "HARNESS SELF-TEST - NOT A SKILL BENCHMARK"
SELFTEST_NOTE = ("This run proves the runner, token parser and checks execute. It says nothing about savings "
                 "with a real model: the selftest agent reports identical usage in every arm.")


def quote(s):
    """Quote one argument for the shell the command runs in (cmd.exe on Windows, sh elsewhere)."""
    return subprocess.list2cmdline([s]) if os.name == "nt" else shlex.quote(s)


SELF = quote(sys.executable) + " " + quote(os.path.join(HERE, "selftest_agent.py"))
PRESETS = {
    "claude": ("claude -p {prompt} --output-format json --dangerously-skip-permissions --max-turns 40{model}",
               " --model {m}", "claude"),
    "gemini": ("gemini -p {prompt} --output-format json --approval-mode=yolo{model}", " -m {m}", "agents"),
    "selftest": (SELF + " good {prompt}", "", "claude"),
    "selftest-noop": (SELF + " noop {prompt}", "", "claude"),
}
SKIP_COPY = {"bench", "bench-results", "__pycache__", ".skeleton", ".git", ".github"}


def skill_version(path):
    try:
        with open(os.path.join(path, "CHANGELOG.md"), encoding="utf-8") as f:
            for ln in f:
                if ln.startswith("## "):
                    return ln[3:].strip()
    except OSError:
        pass
    return "unknown"


def install(work, how, skill_dir):
    """Install a SKELETON copy into the work folder the way a user would."""
    if how == "claude":
        dest = os.path.join(work, ".claude", "skills", "skeleton")
        shutil.copy(os.path.join(skill_dir, "adapters", "CLAUDE.md"), os.path.join(work, "CLAUDE.md"))
    else:
        dest = os.path.join(work, ".agents", "skills", "skeleton")
        for name in ("AGENTS.md", "GEMINI.md"):
            shutil.copy(os.path.join(skill_dir, "adapters", name), os.path.join(work, name))
    shutil.copytree(skill_dir, dest, ignore=lambda d, names: [n for n in names if n in SKIP_COPY])
    if how == "claude":
        with open(os.path.join(skill_dir, "hooks", "claude-settings.json"), encoding="utf-8") as f:
            settings = json.load(f)
        for groups in settings["hooks"].values():
            for g in groups:
                for h in g["hooks"]:
                    h["command"] = sys.executable  # a full path that is known to start Python
        with open(os.path.join(work, ".claude", "settings.json"), "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
    return dest


def make_shim():
    """A folder with python3 (and python) that run sys.executable: prompts can say python3 on any OS
    without rewriting any fixture file."""
    d = tempfile.mkdtemp(prefix="skb-shim-")
    for name in ("python3", "python"):
        with open(os.path.join(d, name + ".cmd"), "w", encoding="utf-8") as f:
            f.write(f'@"{sys.executable}" %*\r\n')
        sh = os.path.join(d, name)
        with open(sh, "w", encoding="utf-8", newline="\n") as f:
            f.write(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
        os.chmod(sh, 0o755)
    return d


def find_json(text):
    """The agent's JSON result: the whole stdout, or the last line that parses."""
    try:
        return json.loads(text)
    except ValueError:
        pass
    for line in reversed(text.strip().splitlines()):
        try:
            return json.loads(line)
        except ValueError:
            continue
    return None


def usage_of(data, stdout):
    """Usage split into fresh input, cache reads, cache writes and output. Knows Claude Code and Gemini CLI."""
    u = {"input": 0, "cache_read": 0, "cache_write": 0, "output": 0, "cost": 0.0, "answer": stdout,
         "measured": False}
    if not isinstance(data, dict):
        return u  # unmeasured: never estimated into the totals
    u["answer"] = str(data.get("result") or data.get("response") or stdout)
    mu = data.get("modelUsage")
    if isinstance(mu, dict) and mu:  # Claude Code: per-model totals for the session
        for m in mu.values():
            u["input"] += int(m.get("inputTokens") or 0)
            u["cache_read"] += int(m.get("cacheReadInputTokens") or 0)
            u["cache_write"] += int(m.get("cacheCreationInputTokens") or 0)
            u["output"] += int(m.get("outputTokens") or 0)
        u["measured"] = True
    elif isinstance(data.get("usage"), dict):
        us = data["usage"]
        u["input"] = int(us.get("input_tokens") or 0)
        u["cache_read"] = int(us.get("cache_read_input_tokens") or 0)
        u["cache_write"] = int(us.get("cache_creation_input_tokens") or 0)
        u["output"] = int(us.get("output_tokens") or 0)
        u["measured"] = True
    models = (data.get("stats") or {}).get("models") if isinstance(data.get("stats"), dict) else None
    if isinstance(models, dict):  # Gemini CLI
        for m in models.values():
            t = (m or {}).get("tokens") or {}
            u["cache_read"] += int(t.get("cached") or 0)
            u["input"] += int(t.get("prompt") or 0) - int(t.get("cached") or 0)
            u["output"] += int(t.get("candidates") or 0) + int(t.get("thoughts") or 0)
        u["measured"] = True
    u["cost"] = float(data.get("total_cost_usd") or 0.0)
    return u


def recovery_audit(work):
    """Every original the skill stored must still hash to its name: (verified, total)."""
    d = os.path.join(work, ".skeleton", "cache")
    if not os.path.isdir(d):
        return 0, 0
    names = [n for n in os.listdir(d) if n.endswith(".txt")]
    ok = 0
    for n in names:
        with open(os.path.join(d, n), "rb") as f:
            ok += hashlib.sha256(f.read()).hexdigest() == n[:-4]
    return ok, len(names)


def run_one(cmd_tpl, task, arm, skill_dir, how, timeout, shim, keep_root, raw_dir, run_no):
    work = tempfile.mkdtemp(prefix=f"skb-{task['id']}-{arm}-", dir=keep_root)
    shutil.copytree(FIXTURE, work, dirs_exist_ok=True)
    if skill_dir:
        install(work, how, skill_dir)
    cmd = cmd_tpl.replace("{prompt}", quote(task["prompt"]))
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PATH=shim + os.pathsep + os.environ.get("PATH", ""))
    t0 = time.time()
    try:
        p = subprocess.run(cmd, shell=True, cwd=work, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, env=env)
        stdout, stderr, code = p.stdout, p.stderr, p.returncode
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        stdout, stderr, code = out, "TIMEOUT", None
    secs = time.time() - t0
    u = usage_of(find_json(stdout), stdout)
    muts = mutations(work)
    try:
        passed, note = task["check"](work, u["answer"])
    except Exception as e:  # a crashing check counts as a failure, never as a pass
        passed, note = False, f"check error: {e}"
    if code is None:
        passed, note = False, "timeout"
    if task["readonly"] and muts:
        passed, note = False, f"read-only task mutated: {muts[:3]}"
    rec_ok, rec_n = recovery_audit(work)
    raw_name = f"{task['id']}__{arm}__r{run_no}.json"
    with open(os.path.join(raw_dir, raw_name), "w", encoding="utf-8") as f:
        json.dump({"task": task["id"], "arm": arm, "run": run_no, "command": cmd, "exit_code": code,
                   "seconds": round(secs, 2), "stdout": stdout, "stderr": stderr, "mutations": muts}, f, indent=1)
    if not keep_root:
        shutil.rmtree(work, ignore_errors=True)
    return {"task": task["id"], "kind": task["kind"], "readonly": task["readonly"], "arm": arm, "run": run_no,
            "passed": bool(passed), "note": note, "input_tokens": u["input"], "cache_read_tokens": u["cache_read"],
            "cache_write_tokens": u["cache_write"], "output_tokens": u["output"],
            "total_tokens": u["input"] + u["cache_read"] + u["cache_write"] + u["output"],
            "cost_usd": round(u["cost"], 6), "seconds": round(secs, 1), "measured": u["measured"],
            "mutations": muts, "recovery_verified": rec_ok, "recovery_stored": rec_n, "raw": f"raw/{raw_name}"}


def negative_control(tasks):
    """No agent, no edits: every check must fail on the untouched fixture (with a no-op answer)."""
    passed = []
    for t in tasks:
        work = tempfile.mkdtemp(prefix="skb-control-")
        try:
            shutil.copytree(FIXTURE, work, dirs_exist_ok=True)
            ok, _ = t["check"](work, "I don't know.")
            if ok:
                passed.append(t["id"])
        finally:
            shutil.rmtree(work, ignore_errors=True)
    return passed


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--agent", choices=sorted(PRESETS), help="preset agent command")
    p.add_argument("--cmd", help="custom agent command; {prompt} is replaced by the quoted prompt")
    p.add_argument("--install", choices=["claude", "agents"], help="how to install the skill (custom --cmd)")
    p.add_argument("--model", help="model name passed to the preset (recorded in meta.json)")
    p.add_argument("--runs", type=int, default=3, help="paired runs per task and arm (default 3)")
    p.add_argument("--current", help="path to a previous SKELETON folder: adds the 'current' arm")
    p.add_argument("--arms", help="comma list from none,current,candidate (default: none,[current,]candidate)")
    p.add_argument("--tasks", help="comma-separated task ids (default: all 24)")
    p.add_argument("--timeout", type=int, default=900, help="seconds per run")
    p.add_argument("--out", help="output folder (default: bench-results/runs/<date>-<agent>-<model>)")
    p.add_argument("--keep", action="store_true", help="keep work folders for inspection")
    a = p.parse_args()
    if bool(a.agent) == bool(a.cmd):
        p.error("give exactly one of --agent or --cmd")
    selftest = bool(a.agent and a.agent.startswith("selftest"))
    if a.agent:
        tpl, model_tpl, how = PRESETS[a.agent]
        tpl = tpl.replace("{model}", model_tpl.replace("{m}", quote(a.model)) if a.model and model_tpl else "")
    else:
        tpl, how = a.cmd, a.install or "agents"
        if "{prompt}" not in tpl:
            p.error("--cmd must contain {prompt}")
    arms = a.arms.split(",") if a.arms else (["none", "current", "candidate"] if a.current else ["none", "candidate"])
    skill_of = {"none": None, "current": os.path.abspath(a.current) if a.current else None, "candidate": SKILL}
    if "current" in arms and not skill_of["current"]:
        p.error("the current arm needs --current PATH")
    tasks = [t for t in TASKS if not a.tasks or t["id"] in a.tasks.split(",")]
    if not tasks:
        p.error("no matching tasks")
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    name = a.agent or "custom"
    out = a.out or (os.path.join("bench-results", "selftest", f"{stamp}-{name}") if selftest
                    else os.path.join("bench-results", "runs", f"{stamp}-{name}-{a.model or 'default'}"))
    if selftest and "selftest" not in out.replace("\\", "/").split("/"):
        p.error("selftest output must go under a 'selftest' folder so it cannot pass for a benchmark")
    raw_dir = os.path.join(out, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    if selftest:
        print(f"*** {SELFTEST_BANNER} ***\n{SELFTEST_NOTE}\n")

    leaky = negative_control(tasks)
    if leaky:
        print(f"NEGATIVE CONTROL FAILED: a no-op passes {leaky}. Fix those checks before running.")
        return 2
    print(f"negative control: a no-op fails all {len(tasks)} checks (good)")

    meta = {"selftest": selftest, "banner": SELFTEST_BANNER if selftest else None, "date": stamp,
            "command": " ".join(sys.argv), "agent": name, "agent_template": tpl, "model": a.model or "default",
            "runs": a.runs, "arms": arms, "tasks": [t["id"] for t in tasks], "install": how,
            "candidate_version": skill_version(SKILL),
            "current_version": skill_version(skill_of["current"]) if skill_of["current"] else None,
            "python": sys.version.split()[0], "os": platform.platform(), "negative_control": "passed"}
    with open(os.path.join(out, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    keep_root = os.path.abspath(os.path.join(out, "work")) if a.keep else None
    if keep_root:
        os.makedirs(keep_root, exist_ok=True)
    shim = make_shim()
    total = len(tasks) * a.runs * len(arms)
    done = 0
    try:
        with open(os.path.join(out, "results.jsonl"), "w", encoding="utf-8") as res:
            for r in range(1, a.runs + 1):
                for i, t in enumerate(tasks):
                    k = (r + i) % len(arms)
                    for arm in arms[k:] + arms[:k]:  # rotate the arm order to spread drift and cache effects
                        row = run_one(tpl, t, arm, skill_of[arm], how, a.timeout, shim, keep_root, raw_dir, r)
                        res.write(json.dumps(row) + "\n")
                        res.flush()
                        done += 1
                        print(f"[{done}/{total}] {t['id']:<18} {arm:<9} {'PASS' if row['passed'] else 'FAIL'} "
                              f"tokens={row['total_tokens']:>9,} {row['seconds']:>6}s"
                              + ("" if row["passed"] else f"  ({row['note']})"), flush=True)
    finally:
        shutil.rmtree(shim, ignore_errors=True)
    rep = subprocess.run([sys.executable, os.path.join(HERE, "report.py"), out], capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    print("\n" + rep.stdout + rep.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
