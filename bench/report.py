#!/usr/bin/env python3
"""Turn a benchmark run folder into a report card (report.md + summary.json).

  python3 report.py bench-results/runs/<run>

Reads meta.json and results.jsonl written by run.py. Reports, per arm: pass
rate, median total tokens with a bootstrap 95% CI, the input / cache / output
split, cost, recovery checks and read-only mutations; then, per skill arm, the
PAIRED difference against the no-skill arm (same task, same run) with a
bootstrap 95% CI, and one row per task. No token value is hard-coded: every
number comes from the raw usage the agent reported. Self-test runs carry the
HARNESS SELF-TEST banner on every output.
"""
import json
import os
import random
import statistics
import sys

BANNER = "HARNESS SELF-TEST - NOT A SKILL BENCHMARK"


def load(run_dir):
    with open(os.path.join(run_dir, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    with open(os.path.join(run_dir, "results.jsonl"), encoding="utf-8") as f:
        rows = [json.loads(ln) for ln in f if ln.strip()]
    return meta, rows


def boot_ci(values, stat=statistics.median, n=2000, seed=0):
    """Percentile bootstrap 95% CI of `stat` over `values`."""
    if not values:
        return None, None
    r = random.Random(seed)
    est = sorted(stat([r.choice(values) for _ in values]) for _ in range(n))
    return est[int(0.025 * n)], est[int(0.975 * n) - 1]


def med(values):
    return statistics.median(values) if values else 0


def fmt(x):
    return f"{x:,.0f}" if x is not None else "n/a"


def summarize(meta, rows):
    arms = meta["arms"]
    by = {a: [r for r in rows if r["arm"] == a] for a in arms}
    s = {"meta": meta, "arms": {}, "paired": {}, "tasks": {}}
    for a, rs in by.items():
        tot = [r["total_tokens"] for r in rs if r["measured"]]
        lo, hi = boot_ci(tot)
        ro = [r for r in rs if r["readonly"]]
        s["arms"][a] = {
            "runs": len(rs), "passed": sum(r["passed"] for r in rs), "measured": len(tot),
            "median_total": med(tot), "ci": [lo, hi],
            "median_input": med([r["input_tokens"] for r in rs if r["measured"]]),
            "median_cache_read": med([r["cache_read_tokens"] for r in rs if r["measured"]]),
            "median_cache_write": med([r["cache_write_tokens"] for r in rs if r["measured"]]),
            "median_output": med([r["output_tokens"] for r in rs if r["measured"]]),
            "cost": round(sum(r["cost_usd"] for r in rs), 4),
            "recovery_verified": sum(r["recovery_verified"] for r in rs),
            "recovery_stored": sum(r["recovery_stored"] for r in rs),
            "readonly_runs": len(ro), "readonly_mutations": sum(1 for r in ro if r["mutations"]),
        }
    base = {(r["task"], r["run"]): r for r in by.get("none", [])}
    for a in arms:
        if a == "none" or not base:
            continue
        pairs = [(base[(r["task"], r["run"])], r) for r in by[a]
                 if (r["task"], r["run"]) in base and r["measured"] and base[(r["task"], r["run"])]["measured"]]
        diffs = [b["total_tokens"] - n["total_tokens"] for n, b in pairs]
        ratios = [b["total_tokens"] / n["total_tokens"] - 1 for n, b in pairs if n["total_tokens"]]
        dlo, dhi = boot_ci(diffs)
        rlo, rhi = boot_ci(ratios)
        s["paired"][a] = {"pairs": len(pairs), "median_diff": med(diffs), "diff_ci": [dlo, dhi],
                          "median_change": med(ratios), "change_ci": [rlo, rhi],
                          "lower_and_ci_excludes_zero": bool(diffs) and dhi is not None and dhi < 0,
                          "no_task_regression": True, "regressions": []}
    tasks = sorted({r["task"] for r in rows}, key=[r["task"] for r in rows].index)
    for t in tasks:
        s["tasks"][t] = {}
        for a in arms:
            rs = [r for r in rows if r["task"] == t and r["arm"] == a]
            s["tasks"][t][a] = {"passed": sum(r["passed"] for r in rs), "runs": len(rs),
                                "median_total": med([r["total_tokens"] for r in rs if r["measured"]]),
                                "cost": round(sum(r["cost_usd"] for r in rs), 4)}
        for a in s["paired"]:
            if s["tasks"][t][a]["passed"] < s["tasks"][t]["none"]["passed"]:
                s["paired"][a]["no_task_regression"] = False
                s["paired"][a]["regressions"].append(t)
    return s


def render(s, run_dir):
    m = s["meta"]
    arms = m["arms"]
    out = []
    if m.get("selftest"):
        out += [f"# {BANNER}", "", "This run proves the runner, token parser and checks execute. It says nothing "
                "about savings with a real model: the selftest agent reports identical usage in every arm. "
                "Do not cite these numbers.", ""]
    else:
        out += ["# SKELETON benchmark report", ""]
    n_tasks = len(m["tasks"])
    a0, a1 = arms[0], arms[-1]
    A0, A1 = s["arms"][a0], s["arms"][a1]
    card = (f"{n_tasks} fixture tasks · agent {m['agent']} · model {m['model']} · N={m['runs']} paired runs · "
            f"{a1} vs {a0} · pass {A1['passed']}/{A1['runs']} vs {A0['passed']}/{A0['runs']} · "
            f"median total tokens {fmt(A1['median_total'])} vs {fmt(A0['median_total'])}")
    if a1 in s["paired"]:
        p = s["paired"][a1]
        lo, hi = p["change_ci"]
        card += (f" · paired change {p['median_change'] * 100:+.1f}%"
                 + (f" (95% CI {lo * 100:+.1f}% to {hi * 100:+.1f}%)" if lo is not None else ""))
    if A1["recovery_stored"]:
        card += f" · recovery {A1['recovery_verified']}/{A1['recovery_stored']}"
    card += f" · read-only mutations {A1['readonly_mutations']} · raw runs: {os.path.join(run_dir, 'raw')}"
    out += ["**Card:** " + card, "",
            f"Date {m['date']} · command `{m['command']}` · candidate {m['candidate_version']}"
            + (f" · current {m['current_version']}" if m.get("current_version") else "")
            + f" · Python {m['python']} · {m['os']} · negative control {m['negative_control']}", ""]
    out += ["| | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    rowdefs = [("Runs passed", lambda x: f"{x['passed']}/{x['runs']}"),
               ("Median total tokens", lambda x: fmt(x["median_total"])),
               ("95% CI (median)", lambda x: f"{fmt(x['ci'][0])} - {fmt(x['ci'][1])}" if x["ci"][0] is not None else "n/a"),
               ("Median fresh input", lambda x: fmt(x["median_input"])),
               ("Median cache read", lambda x: fmt(x["median_cache_read"])),
               ("Median cache write", lambda x: fmt(x["median_cache_write"])),
               ("Median output", lambda x: fmt(x["median_output"])),
               ("Cost (USD, total)", lambda x: f"{x['cost']:.4f}"),
               ("Recovery verified", lambda x: f"{x['recovery_verified']}/{x['recovery_stored']}" if x["recovery_stored"] else "n/a"),
               ("Read-only mutations", lambda x: f"{x['readonly_mutations']} of {x['readonly_runs']}"),
               ("Runs with measured usage", lambda x: f"{x['measured']}/{x['runs']}")]
    for label, f in rowdefs:
        out.append(f"| {label} | " + " | ".join(f(s["arms"][a]) for a in arms) + " |")
    out.append("")
    for a, p in s["paired"].items():
        lo, hi = p["diff_ci"]
        clo, chi = p["change_ci"]
        out += [f"## Paired: {a} vs none ({p['pairs']} pairs)", "",
                f"- Median paired difference: {fmt(p['median_diff'])} tokens"
                + (f" (95% CI {fmt(lo)} to {fmt(hi)})" if lo is not None else ""),
                f"- Median paired change: {p['median_change'] * 100:+.1f}%"
                + (f" (95% CI {clo * 100:+.1f}% to {chi * 100:+.1f}%)" if clo is not None else ""),
                f"- Saving claim allowed: {'yes' if p['lower_and_ci_excludes_zero'] and p['no_task_regression'] else 'NO'}"
                f" (needs a CI entirely below zero and no task passing less often than without the skill"
                + (f"; regressions: {', '.join(p['regressions'])}" if p["regressions"] else "") + ")", ""]
    out += ["## Per task (median total tokens; runs passed)", "",
            "| Task | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    for t, d in s["tasks"].items():
        out.append(f"| {t} | " + " | ".join(f"{fmt(d[a]['median_total'])} ({d[a]['passed']}/{d[a]['runs']})"
                                            for a in arms) + " |")
    with open(os.path.join(run_dir, "results.jsonl"), encoding="utf-8") as f:
        fails = [json.loads(ln) for ln in f if ln.strip()]
    fails = [r for r in fails if not r["passed"]]
    if fails:
        out += ["", "## Failures (published, not hidden)", ""]
        out += [f"- {r['task']} ({r['arm']}, run {r['run']}): {r['note']} — {r['raw']}" for r in fails]
    out += ["", "Rules: a saving counts only if every task passes at least as often with the skill, the paired CI "
            "lies entirely below zero, and read-only mutations are 0 (otherwise the run is invalid). Prompt "
            "overhead is included: totals are the agent's own reported usage for the whole session."]
    if m.get("selftest"):
        out += ["", f"*{BANNER}*"]
    return "\n".join(out) + "\n"


def main():
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    run_dir = sys.argv[1]
    meta, rows = load(run_dir)
    s = summarize(meta, rows)
    text = render(s, run_dir)
    with open(os.path.join(run_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(run_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1)
    print(text)
    invalid = any(v["readonly_mutations"] for v in s["arms"].values())
    if invalid:
        print("RUN INVALID: read-only tasks were mutated.")
    return 1 if invalid else 0


if __name__ == "__main__":
    sys.exit(main())
