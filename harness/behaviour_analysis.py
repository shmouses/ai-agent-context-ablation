"""How agents spent their turns, from the raw stream-json logs in results/raw/.

Every number here is computed from recorded events: per-turn token usage reported by
Claude Code, tool calls, and the size of each tool result. Nothing is estimated.

Writes results/behaviour.json and six charts. Run after analyze.py:
    python harness/behaviour_analysis.py
"""
from __future__ import annotations

import json
import re
import statistics as st
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
ARMS = ["lean", "documented", "drifted", "enforced"]
TASKS = ["T1_coupons", "T2_tax_bug", "T3_refunds", "T4_bulk_restock", "T5_loyalty"]
CONDS = [a + g for a in ARMS for g in ("", "+graph")]


def load_runs() -> list[dict]:
    rows = [json.loads(l) for l in (RESULTS / "runs.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    for r in rows:
        r["solved"] = r["hidden_passed"] == r["hidden_total"] and r["regress_passed"] == r["regress_total"]
        r["cond"] = r["arm"] + ("+graph" if r["graph"] else "")
    return rows


def tool_kind(name: str, inp: dict) -> str:
    if name == "Bash":
        cmd = str(inp.get("command", ""))
        if "graphify" in cmd:
            return "graphify"
        if "pytest" in cmd:
            return "tests"
        if re.search(r"\b(grep|rg|find|ls)\b", cmd):
            return "search"
        return "other shell"
    if name in ("Grep", "Glob"):
        return "search"
    if name == "Read":
        return "read"
    if name in ("Edit", "Write"):
        return "edit"
    return "other"


def parse(run_id: str) -> dict:
    turns: dict[str, int] = {}  # message id -> context size (input + cache read + cache write)
    order: list[str] = []
    calls: list[tuple[str, dict, str]] = []  # (kind, input, tool_use_id)
    result_chars: dict[str, int] = {}
    for line in (RESULTS / "raw" / f"{run_id}.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        msg = ev.get("message") or {}
        if ev.get("type") == "assistant":
            mid = msg.get("id")
            u = msg.get("usage") or {}
            if mid and mid not in turns:
                turns[mid] = u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                order.append(mid)
            for b in msg.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    calls.append((tool_kind(b.get("name", ""), b.get("input") or {}), b.get("input") or {}, b.get("id")))
        elif ev.get("type") == "user":
            for b in msg.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    c = b.get("content")
                    text = c if isinstance(c, str) else "".join(x.get("text", "") for x in c or [] if isinstance(x, dict))
                    result_chars[b.get("tool_use_id")] = len(text)
    kinds = [k for k, _, _ in calls]
    first_edit = next((i for i, k in enumerate(kinds) if k == "edit"), len(kinds))
    read_paths = [str(i.get("file_path", "")).replace("\\", "/") for k, i, _ in calls if k == "read"]
    by_kind_chars = defaultdict(int)
    for k, _, tid in calls:
        by_kind_chars[k] += result_chars.get(tid, 0)
    return {
        "context": [turns[m] for m in order],
        "calls_before_first_edit": first_edit,
        "test_runs": kinds.count("tests"),
        "result_chars": dict(by_kind_chars),
        "read_docs": any(p.endswith(".md") for p in read_paths),
        "read_legacy": any(p.endswith("legacy_pricing.py") for p in read_paths),
        "read_clock": any(p.endswith("clock.py") for p in read_paths),
    }


def main() -> int:
    rows = load_runs()
    logs = {r["run_id"]: parse(r["run_id"]) for r in rows}
    by_cond = defaultdict(list)
    for r in rows:
        by_cond[r["cond"]].append(r)

    out: dict = {}
    out["start_context_tokens"] = {c: st.mean(logs[r["run_id"]]["context"][0] for r in by_cond[c]) for c in CONDS}
    out["final_context_tokens"] = {c: st.mean(logs[r["run_id"]]["context"][-1] for r in by_cond[c]) for c in CONDS}
    out["calls_before_first_edit"] = {c: st.mean(logs[r["run_id"]]["calls_before_first_edit"] for r in by_cond[c]) for c in CONDS}
    out["test_runs"] = {c: st.mean(logs[r["run_id"]]["test_runs"] for r in by_cond[c]) for c in CONDS}
    kinds = ["read", "graphify", "tests", "search", "other shell", "edit"]
    out["tool_output_chars"] = {
        c: {k: st.mean(logs[r["run_id"]]["result_chars"].get(k, 0) for r in by_cond[c]) for k in kinds} for c in CONDS
    }
    out["reads"] = {
        arm: {
            "docs": sum(logs[r["run_id"]]["read_docs"] for r in rows if r["arm"] == arm),
            "legacy_pricing.py": sum(logs[r["run_id"]]["read_legacy"] for r in rows if r["arm"] == arm),
            "clock.py": sum(logs[r["run_id"]]["read_clock"] for r in rows if r["arm"] == arm),
            "n": sum(r["arm"] == arm for r in rows),
        }
        for arm in ARMS
    }
    # T5 loyalty in drifted: did reading clock.py protect against the wall-clock trap?
    t5d = [r for r in rows if r["arm"] == "drifted" and r["task"] == "T5_loyalty"]
    out["drifted_T5_clock"] = [
        {"run": r["run_id"], "read_clock_py": logs[r["run_id"]]["read_clock"], "solved": r["solved"]} for r in t5d
    ]
    out["cost_task_cond"] = {
        t: {c: st.mean(r["cost_usd"] for r in by_cond[c] if r["task"] == t) for c in CONDS} for t in TASKS
    }
    # graph overhead decomposition: extra context at turn 1 vs extra tool output
    out["graph_overhead"] = {
        arm: {
            "start_context_delta": out["start_context_tokens"][arm + "+graph"] - out["start_context_tokens"][arm],
            "graphify_output_chars": out["tool_output_chars"][arm + "+graph"]["graphify"],
            "read_output_chars_delta": out["tool_output_chars"][arm + "+graph"]["read"] - out["tool_output_chars"][arm]["read"],
            "turns_delta": st.mean(len(logs[r["run_id"]]["context"]) for r in by_cond[arm + "+graph"]) - st.mean(len(logs[r["run_id"]]["context"]) for r in by_cond[arm]),
        }
        for arm in ARMS
    }
    (RESULTS / "behaviour.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    charts(rows, logs, out)
    print(json.dumps(out, indent=2))
    return 0


def charts(rows, logs, out) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    col = {"lean": "#0a7656", "documented": "#2747c9", "drifted": "#c27a12", "enforced": "#7a4fb5"}

    def style(ax, title):
        ax.set_title(title, fontsize=10, loc="left")
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=8)

    # 1. Context growth per turn (median across runs), no graph solid, graph dashed
    fig, ax = plt.subplots(figsize=(7.5, 3.8), dpi=150)
    for arm in ARMS:
        for graph, ls in ((False, "-"), (True, "--")):
            series = [logs[r["run_id"]]["context"] for r in rows if r["arm"] == arm and r["graph"] == graph]
            n = max(len(s) for s in series)
            med = []
            for i in range(n):
                vals = [s[i] for s in series if len(s) > i]
                if len(vals) < len(series) / 2:
                    break
                med.append(st.median(vals) / 1000)
            ax.plot(range(1, len(med) + 1), med, ls, color=col[arm], lw=1.6, label=f"{arm}{' + graph' if graph else ''}")
    ax.set_xlabel("model turn", fontsize=8)
    ax.set_ylabel("context size (k tokens)", fontsize=8)
    ax.legend(fontsize=7, frameon=False, ncol=2)
    style(ax, "Context the model re-reads on every turn (median run)")
    fig.tight_layout(); fig.savefig(RESULTS / "context_growth.png"); plt.close(fig)

    # 2. Where tool-output tokens come from
    fig, ax = plt.subplots(figsize=(7.5, 3.6), dpi=150)
    kinds = ["read", "graphify", "tests", "search", "other shell"]
    kcol = {"read": "#2747c9", "graphify": "#c27a12", "tests": "#0a7656", "search": "#8a9a93", "other shell": "#c9d3cf"}
    bottom = [0.0] * len(CONDS)
    for k in kinds:
        vals = [out["tool_output_chars"][c][k] / 4000 for c in CONDS]  # ~4 chars per token, thousands
        ax.bar([c.replace("+graph", "\n+graph") for c in CONDS], vals, bottom=bottom, color=kcol[k], label=k, width=.65)
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax.legend(fontsize=7, frameon=False, ncol=5)
    ax.set_ylabel("k tokens (chars / 4)", fontsize=8)
    style(ax, "Tool output fed back to the model, by tool (mean per run)")
    fig.tight_layout(); fig.savefig(RESULTS / "tool_output.png"); plt.close(fig)

    # 3. Exploration before first edit
    fig, ax = plt.subplots(figsize=(7.5, 3.2), dpi=150)
    vals = [out["calls_before_first_edit"][c] for c in CONDS]
    bars = ax.bar([c.replace("+graph", "\n+graph") for c in CONDS], vals,
                  color=[col[c.split("+")[0]] for c in CONDS], alpha=1, width=.65)
    for b, c in zip(bars, CONDS):
        if "+graph" in c:
            b.set_alpha(.55)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.1f}", ha="center", va="bottom", fontsize=8)
    style(ax, "Tool calls before the first edit (mean)")
    fig.tight_layout(); fig.savefig(RESULTS / "explore_before_edit.png"); plt.close(fig)

    # 4. Cost vs turns, failures marked
    fig, ax = plt.subplots(figsize=(7, 3.8), dpi=150)
    for arm in ARMS:
        ok = [r for r in rows if r["arm"] == arm and r["solved"]]
        bad = [r for r in rows if r["arm"] == arm and not r["solved"]]
        ax.scatter([r["num_turns"] for r in ok], [r["cost_usd"] for r in ok], s=18, color=col[arm], alpha=.75, label=arm)
        if bad:
            ax.scatter([r["num_turns"] for r in bad], [r["cost_usd"] for r in bad], s=46, facecolors="none",
                       edgecolors="#b3261e", linewidths=1.4, label="failed (drifted)")
    ax.set_xlabel("turns", fontsize=8)
    ax.set_ylabel("cost (USD)", fontsize=8)
    ax.legend(fontsize=7, frameon=False)
    style(ax, "Every run: cost vs turns (red rings = failed hidden tests)")
    fig.tight_layout(); fig.savefig(RESULTS / "cost_vs_turns.png"); plt.close(fig)

    # 5. Cost heatmap task x condition
    fig, ax = plt.subplots(figsize=(8, 3.4), dpi=150)
    grid = [[out["cost_task_cond"][t][c] for c in CONDS] for t in TASKS]
    im = ax.imshow(grid, cmap="Blues", aspect="auto")
    ax.set_xticks(range(len(CONDS)), [c.replace("+graph", "\n+graph") for c in CONDS], fontsize=7)
    ax.set_yticks(range(len(TASKS)), [t.split("_", 1)[1].replace("_", " ") for t in TASKS], fontsize=8)
    for i, row in enumerate(grid):
        for j, v in enumerate(row):
            ax.text(j, i, f"${v:.2f}", ha="center", va="center", fontsize=7, color="white" if v > .33 else "black")
    ax.set_title("Mean cost per run, by task and condition", fontsize=10, loc="left")
    fig.tight_layout(); fig.savefig(RESULTS / "cost_heatmap.png"); plt.close(fig)

    # 6. Starting context per condition
    fig, ax = plt.subplots(figsize=(7.5, 3.2), dpi=150)
    vals = [out["start_context_tokens"][c] / 1000 for c in CONDS]
    bars = ax.bar([c.replace("+graph", "\n+graph") for c in CONDS], vals, color=[col[c.split("+")[0]] for c in CONDS], width=.65)
    for b, c in zip(bars, CONDS):
        if "+graph" in c:
            b.set_alpha(.55)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.1f}k", ha="center", va="bottom", fontsize=8)
    style(ax, "Context on the first turn, before any tool call (k tokens)")
    fig.tight_layout(); fig.savefig(RESULTS / "start_context.png"); plt.close(fig)


if __name__ == "__main__":
    raise SystemExit(main())
