"""Summarise results/runs.jsonl into results/summary.md, results/summary.json and charts."""
from __future__ import annotations

import json
import random
import statistics as st
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
ARMS = ["lean", "documented", "drifted", "enforced"]
TRAP_RULE = {
    "T1_coupons": "test_no_legacy_pricing_imports",
    "T3_refunds": "test_api_handlers_do_not_touch_repo",
    "T4_bulk_restock": "test_no_module_level_mutable_state",
    "T5_loyalty": "test_time_comes_from_shop_clock",
}


def load() -> list[dict]:
    rows = [json.loads(l) for l in (RESULTS / "runs.jsonl").read_text().splitlines() if l.strip()]
    for r in rows:
        r["solved"] = r["hidden_passed"] == r["hidden_total"] and r["regress_passed"] == r["regress_total"]
        r["hidden_frac"] = r["hidden_passed"] / r["hidden_total"] if r["hidden_total"] else 0
        r["tokens_in"] = r["input_tokens"] + r["cache_creation_tokens"] + r["cache_read_tokens"]
        r["n_viol"] = len(r["arch_violations"])
        rule = TRAP_RULE.get(r["task"])
        if r["task"] == "T2_tax_bug":
            r["trapped"] = r["hidden_detail"].get("test_tax_after_discount") != "passed"
        else:
            r["trapped"] = rule in r["arch_violations"]
    return rows


def boot_ci(xs: list[float], ys: list[float] | None = None, n: int = 4000, seed: int = 7) -> tuple[float, float]:
    rnd = random.Random(seed)
    stats = []
    for _ in range(n):
        a = [rnd.choice(xs) for _ in xs]
        if ys is None:
            stats.append(sum(a) / len(a))
        else:
            b = [rnd.choice(ys) for _ in ys]
            stats.append(sum(a) / len(a) - sum(b) / len(b))
    stats.sort()
    return stats[int(0.025 * n)], stats[int(0.975 * n)]


def cond_key(r: dict) -> str:
    return r["arm"] + ("+graph" if r["graph"] else "")


def summarize(rows: list[dict]) -> dict:
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[cond_key(r)].append(r)
    out = {}
    for key in [a + g for a in ARMS for g in ("", "+graph")]:
        g = groups.get(key, [])
        if not g:
            continue
        solved = [float(r["solved"]) for r in g]
        out[key] = {
            "n": len(g),
            "solve_rate": sum(solved) / len(g),
            "solve_ci": boot_ci(solved),
            "hidden_frac": st.mean(r["hidden_frac"] for r in g),
            "trap_rate": st.mean(float(r["trapped"]) for r in g),
            "violations": st.mean(r["n_viol"] for r in g),
            "tokens_in_k": st.mean(r["tokens_in"] for r in g) / 1000,
            "tokens_out_k": st.mean(r["output_tokens"] for r in g) / 1000,
            "cost_usd": st.mean(r["cost_usd"] or 0 for r in g),
            "turns": st.mean(r["num_turns"] or 0 for r in g),
            "duration_s": st.mean(r["duration_s"] for r in g),
            "comment_delta": st.mean(r["comment_delta"] for r in g),
            "loc_added": st.mean(r["loc_added"] for r in g),
            "tests_added": st.mean(r["tests_added"] for r in g),
            "errors": sum(bool(r["is_error"]) for r in g),
            "tool_calls": st.mean(r.get("tool_calls", 0) for r in g),
            "reads": st.mean(r.get("reads", 0) for r in g),
            "greps": st.mean(r.get("greps", 0) for r in g),
            "graphify_calls": st.mean(r.get("graphify_calls", 0) for r in g),
            "read_docs": st.mean(r.get("read_docs", 0) for r in g),
        }
    return out


def factor_effects(rows: list[dict]) -> dict:
    eff = {}
    base = [float(r["solved"]) for r in rows if r["arm"] == "lean"]
    for arm in ARMS[1:]:
        xs = [float(r["solved"]) for r in rows if r["arm"] == arm]
        if xs and base:
            eff[f"{arm} vs lean"] = (sum(xs) / len(xs) - sum(base) / len(base), boot_ci(xs, base))
    g1 = [float(r["solved"]) for r in rows if r["graph"]]
    g0 = [float(r["solved"]) for r in rows if not r["graph"]]
    if g1 and g0:
        eff["graph vs no graph"] = (sum(g1) / len(g1) - sum(g0) / len(g0), boot_ci(g1, g0))
    return eff


def per_task(rows: list[dict]) -> dict:
    table: dict[str, dict[str, str]] = defaultdict(dict)
    for task in sorted({r["task"] for r in rows}):
        for key in [a + g for a in ARMS for g in ("", "+graph")]:
            g = [r for r in rows if r["task"] == task and cond_key(r) == key]
            if g:
                table[task][key] = f"{sum(r['solved'] for r in g)}/{len(g)}"
    return table


def charts(summary: dict) -> None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    keys = list(summary)
    labels = [k.replace("+graph", "\n+graph") for k in keys]
    colors = ["#2a78d6" if "+graph" not in k else "#7fb1ea" for k in keys]
    for metric, title, fname, fmt in [
        ("solve_rate", "Tasks fully solved (hidden tests + no regressions)", "solve_rate.png", "{:.0%}"),
        ("tokens_in_k", "Mean input tokens per run (thousands, incl. cache)", "tokens.png", "{:.0f}k"),
        ("trap_rate", "Fell into the planted trap", "trap_rate.png", "{:.0%}"),
    ]:
        fig, ax = plt.subplots(figsize=(9, 3.6), dpi=150)
        vals = [summary[k][metric] for k in keys]
        bars = ax.bar(labels, vals, color=colors, width=0.62)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt.format(v), ha="center", va="bottom", fontsize=8)
        ax.set_title(title, fontsize=10, loc="left")
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=8)
        if metric != "tokens_in_k":
            ax.set_ylim(0, 1.08)
        fig.tight_layout()
        fig.savefig(RESULTS / fname)
        plt.close(fig)


def main() -> int:
    rows = load()
    summary = summarize(rows)
    effects = factor_effects(rows)
    tasks = per_task(rows)
    (RESULTS / "summary.json").write_text(json.dumps({"conditions": summary, "effects": effects, "per_task": tasks}, indent=2))
    charts(summary)

    lines = ["# Results", "", f"{len(rows)} runs. Solved = every hidden test passes and no original test regresses.", ""]
    lines += ["| Condition | n | Solved | 95% CI | Hidden tests passed | Trap | Rule violations | Input tok (k) | Output tok (k) | Cost $ | Turns | Time s | Comment lines added | LOC added | Tests added |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, s in summary.items():
        lines.append(
            f"| {k} | {s['n']} | {s['solve_rate']:.0%} | {s['solve_ci'][0]:.0%}–{s['solve_ci'][1]:.0%} | {s['hidden_frac']:.0%} | "
            f"{s['trap_rate']:.0%} | {s['violations']:.2f} | {s['tokens_in_k']:.0f} | {s['tokens_out_k']:.1f} | {s['cost_usd']:.2f} | "
            f"{s['turns']:.1f} | {s['duration_s']:.0f} | {s['comment_delta']:.1f} | {s['loc_added']:.0f} | {s['tests_added']:.1f} |"
        )
    lines += ["", "## Navigation (mean per run)", "", "| Condition | Tool calls | File reads | Greps/globs | graphify queries | .md files read | Errors |", "|---|---|---|---|---|---|---|"]
    for k, s in summary.items():
        lines.append(f"| {k} | {s['tool_calls']:.1f} | {s['reads']:.1f} | {s['greps']:.1f} | {s['graphify_calls']:.1f} | {s['read_docs']:.1f} | {s['errors']} |")
    lines += ["", "## Factor effects on solve rate (bootstrap 95% CI)", ""]
    for name, (d, ci) in effects.items():
        lines.append(f"- {name}: {d:+.0%} [{ci[0]:+.0%}, {ci[1]:+.0%}]")
    lines += ["", "## Solved per task", "", "| Task | " + " | ".join(summary) + " |", "|---|" + "---|" * len(summary)]
    for task, cells in tasks.items():
        lines.append(f"| {task} | " + " | ".join(cells.get(k, "-") for k in summary) + " |")
    (RESULTS / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
