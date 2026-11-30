"""Deeper analysis of results/runs.jsonl and the raw session logs.

Writes results/analysis.json and four charts. results/ANALYSIS.md interprets them.

Run after analyze.py:  python harness/deep_analysis.py
"""
from __future__ import annotations

import json
import random
import re
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
ARMS = ["lean", "documented", "drifted", "enforced"]
TASKS = ["T1_coupons", "T2_tax_bug", "T3_refunds", "T4_bulk_restock", "T5_loyalty"]
RULES = [
    "test_no_legacy_pricing_imports",
    "test_no_floats_for_money",
    "test_time_comes_from_shop_clock",
    "test_api_handlers_do_not_touch_repo",
    "test_events_are_constants_with_dotted_names",
    "test_no_module_level_mutable_state",
]


def load() -> list[dict]:
    rows = [json.loads(l) for l in (RESULTS / "runs.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    for r in rows:
        r["solved"] = r["hidden_passed"] == r["hidden_total"] and r["regress_passed"] == r["regress_total"]
        r["tokens_in"] = r["input_tokens"] + r["cache_creation_tokens"] + r["cache_read_tokens"]
    return rows


def events(run_id: str) -> list[dict]:
    path = RESULTS / "raw" / f"{run_id}.jsonl"
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


def session_facts(run_id: str) -> dict:
    """What the agent did during the run, from the stream-json log."""
    ran_tests = rule_failed_midrun = cited_docs = False
    for ev in events(run_id):
        msg = ev.get("message") or {}
        for block in msg.get("content") or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and "pytest" in str((block.get("input") or {}).get("command", "")):
                ran_tests = True
            if block.get("type") == "tool_result":
                text = json.dumps(block.get("content"))
                if "test_architecture" in text and re.search(r"FAILED|failed", text):
                    rule_failed_midrun = True
            if block.get("type") == "text" and re.search(r"CLAUDE\.md|conventions?\.md|architecture\.md|per the (docs|conventions)|documented convention", block.get("text", ""), re.I):
                cited_docs = True
    return {"ran_tests": ran_tests, "rule_failed_midrun": rule_failed_midrun, "cited_docs": cited_docs}


def fisher_one_sided(a_succ: int, a_n: int, b_succ: int, b_n: int) -> float:
    """P(group A has this few or fewer successes) under the hypergeometric null."""
    from math import comb
    total_s, total = a_succ + b_succ, a_n + b_n
    denom = comb(total, a_n)
    return sum(comb(total_s, k) * comb(total - total_s, a_n - k) for k in range(0, a_succ + 1)) / denom


def boot_diff(xs: list[float], ys: list[float], n: int = 4000, seed: int = 11) -> tuple[float, float]:
    rnd = random.Random(seed)
    d = sorted(st.mean(rnd.choices(xs, k=len(xs))) - st.mean(rnd.choices(ys, k=len(ys))) for _ in range(n))
    return d[int(.025 * n)], d[int(.975 * n)]


def main() -> int:
    rows = load()
    by_arm = defaultdict(list)
    for r in rows:
        by_arm[r["arm"]].append(r)
    out: dict = {"n_runs": len(rows)}

    # 1. Solve rates and significance
    others = [r for r in rows if r["arm"] != "drifted"]
    d = by_arm["drifted"]
    out["drifted_vs_rest"] = {
        "drifted": f"{sum(r['solved'] for r in d)}/{len(d)}",
        "rest": f"{sum(r['solved'] for r in others)}/{len(others)}",
        "fisher_one_sided_p": fisher_one_sided(sum(r["solved"] for r in d), len(d), sum(r["solved"] for r in others), len(others)),
        "vs_lean_p": fisher_one_sided(sum(r["solved"] for r in d), len(d), sum(r["solved"] for r in by_arm["lean"]), len(by_arm["lean"])),
    }

    # 2. Cost, tokens, time per arm (no-graph runs, so arms compare directly) and cost per solved task
    lean0 = [r for r in by_arm["lean"] if not r["graph"]]
    arms = {}
    for arm in ARMS:
        g0 = [r for r in by_arm[arm] if not r["graph"]]
        allr = by_arm[arm]
        solved = sum(r["solved"] for r in allr)
        arms[arm] = {
            "cost": st.mean(r["cost_usd"] for r in g0),
            "cost_ci_vs_lean": boot_diff([r["cost_usd"] for r in g0], [r["cost_usd"] for r in lean0]),
            "cost_per_solved_all": sum(r["cost_usd"] for r in allr) / solved if solved else None,
            "cache_read_k": st.mean(r["cache_read_tokens"] for r in g0) / 1000,
            "cache_write_k": st.mean(r["cache_creation_tokens"] for r in g0) / 1000,
            "output_k": st.mean(r["output_tokens"] for r in g0) / 1000,
            "turns": st.mean(r["num_turns"] for r in g0),
            "minutes": st.mean(r["duration_s"] for r in g0) / 60,
            "comment_lines": st.mean(r["comment_delta"] for r in g0),
            "loc_added": st.mean(r["loc_added"] for r in g0),
            "tests_added": st.mean(r["tests_added"] for r in g0),
            "hidden_pass_frac": st.mean(r["hidden_passed"] / r["hidden_total"] for r in allr),
        }
    out["arms"] = arms

    # 3. Graph effect within each arm
    graph = {}
    for arm in ARMS:
        g0 = [r for r in by_arm[arm] if not r["graph"]]
        g1 = [r for r in by_arm[arm] if r["graph"]]
        graph[arm] = {
            "solved": f"{sum(r['solved'] for r in g0)}/{len(g0)} -> {sum(r['solved'] for r in g1)}/{len(g1)}",
            "cost_change_pct": 100 * (st.mean(r["cost_usd"] for r in g1) / st.mean(r["cost_usd"] for r in g0) - 1),
            "reads": (st.mean(r["reads"] for r in g0), st.mean(r["reads"] for r in g1)),
            "greps": (st.mean(r["greps"] for r in g0), st.mean(r["greps"] for r in g1)),
            "graphify_calls": st.mean(r["graphify_calls"] for r in g1),
            "violations": (st.mean(len(r["arch_violations"]) for r in g0), st.mean(len(r["arch_violations"]) for r in g1)),
        }
    out["graph"] = graph

    # 4. Rule violations by rule and arm
    out["violations_by_rule"] = {
        rule: {arm: sum(rule in r["arch_violations"] for r in by_arm[arm]) for arm in ARMS} for rule in RULES
    }

    # 5. Hidden-test pass fraction by task and arm
    out["task_arm_pass"] = {
        t: {arm: round(st.mean(r["hidden_passed"] / r["hidden_total"] for r in by_arm[arm] if r["task"] == t), 3) for arm in ARMS}
        for t in TASKS
    }

    # 6. Replicate agreement: same cell, same solved outcome in r1 and r2
    cells = defaultdict(dict)
    for r in rows:
        cells[(r["arm"], r["graph"], r["task"])][r["rep"]] = r["solved"]
    agree = [v[1] == v[2] for v in cells.values() if 1 in v and 2 in v]
    out["replicate_agreement"] = f"{sum(agree)}/{len(agree)}"

    # 7. Behaviour from the session logs
    facts = {r["run_id"]: session_facts(r["run_id"]) for r in rows}
    out["behaviour"] = {
        arm: {
            "ran_tests": sum(facts[r["run_id"]]["ran_tests"] for r in by_arm[arm]),
            "architecture_rule_failed_during_run": sum(facts[r["run_id"]]["rule_failed_midrun"] for r in by_arm[arm]),
            "cited_docs_in_messages": sum(facts[r["run_id"]]["cited_docs"] for r in by_arm[arm]),
            "n": len(by_arm[arm]),
        }
        for arm in ARMS
    }
    failed = [r for r in rows if not r["solved"]]
    out["failed_runs"] = [
        {"run_id": r["run_id"], "hidden": f"{r['hidden_passed']}/{r['hidden_total']}", "rules_broken": r["arch_violations"],
         "cited_docs": facts[r["run_id"]]["cited_docs"], "agent_said_done": not r["is_error"]}
        for r in failed
    ]

    # 8. Did failing runs know they failed? Their own tests passed.
    out["failed_runs_own_tests_added"] = sum(r["tests_added"] > 0 for r in failed)

    (RESULTS / "analysis.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    charts(out)
    print(json.dumps(out, indent=2))
    return 0


def charts(out: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    green, amber, blue, grey = "#0a7656", "#c27a12", "#2747c9", "#8a9a93"
    colors = [green, green, amber, green]

    def style(ax, title):
        ax.set_title(title, fontsize=10, loc="left")
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=8)

    # Cost per solved task
    fig, ax = plt.subplots(figsize=(7, 3.2), dpi=150)
    vals = [out["arms"][a]["cost_per_solved_all"] for a in ARMS]
    bars = ax.bar(ARMS, vals, color=colors, width=.6)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, f"${v:.2f}", ha="center", va="bottom", fontsize=8)
    style(ax, "Cost per solved task (all spend / tasks solved)")
    fig.tight_layout(); fig.savefig(RESULTS / "cost_per_solved.png"); plt.close(fig)

    # Hidden-test pass heatmap
    fig, ax = plt.subplots(figsize=(7, 3.4), dpi=150)
    grid = [[out["task_arm_pass"][t][a] for a in ARMS] for t in TASKS]
    im = ax.imshow(grid, cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(ARMS)), ARMS, fontsize=8)
    ax.set_yticks(range(len(TASKS)), [t.split("_", 1)[1].replace("_", " ") for t in TASKS], fontsize=8)
    for i, row in enumerate(grid):
        for j, v in enumerate(row):
            ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=8)
    ax.set_title("Hidden tests passed, by task and version", fontsize=10, loc="left")
    fig.tight_layout(); fig.savefig(RESULTS / "task_heatmap.png"); plt.close(fig)

    # Token composition
    fig, ax = plt.subplots(figsize=(7, 3.2), dpi=150)
    reads = [out["arms"][a]["cache_read_k"] for a in ARMS]
    writes = [out["arms"][a]["cache_write_k"] for a in ARMS]
    ax.bar(ARMS, reads, color=blue, width=.6, label="cache reads")
    ax.bar(ARMS, writes, bottom=reads, color=grey, width=.6, label="cache writes")
    ax.legend(fontsize=8, frameon=False)
    style(ax, "Input tokens per run, thousands (no-graph runs)")
    fig.tight_layout(); fig.savefig(RESULTS / "token_mix.png"); plt.close(fig)

    # Violations by rule
    fig, ax = plt.subplots(figsize=(7, 3.4), dpi=150)
    rules = [r for r in RULES if any(out["violations_by_rule"][r].values())]
    for k, arm in enumerate(ARMS):
        ax.barh([i + k * .2 for i in range(len(rules))], [out["violations_by_rule"][r][arm] for r in rules],
                height=.2, color=[green, blue, amber, grey][k], label=arm)
    ax.set_yticks([i + .3 for i in range(len(rules))], [r.replace("test_", "").replace("_", " ") for r in rules], fontsize=8)
    ax.legend(fontsize=8, frameon=False)
    style(ax, "Runs breaking each codebase rule (of 20 per version)")
    fig.tight_layout(); fig.savefig(RESULTS / "violations_by_rule.png"); plt.close(fig)


if __name__ == "__main__":
    raise SystemExit(main())
