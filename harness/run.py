"""Run the experiment: one fresh, isolated headless Claude Code session per cell.

Each run:
  1. copies variants/<condition> to a temp dir and commits it as a git repo,
  2. runs `claude -p <task prompt>` there (project settings only: no user
     plugins, skills, MCP servers or memory),
  3. grades the result with harness/grade.py,
  4. appends one JSON line to results/runs.jsonl and saves the diff.

Re-running skips run ids already in runs.jsonl, so it is resumable.

Usage: python harness/run.py --reps 2 --parallel 4 [--conditions lean,drifted+graph] [--tasks T1_coupons]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness"))
from grade import grade  # noqa: E402

CONDITIONS = [f"{a}{g}" for a in ("lean", "documented", "drifted", "enforced") for g in ("", "+graph")]
TASKS = sorted(p.name for p in (ROOT / "tasks").iterdir() if p.is_dir())
SUFFIX = "\n\nWork autonomously; nobody is available to answer questions."
RESULTS = ROOT / "results"
LOCK = threading.Lock()


def env() -> dict[str, str]:
    # Drop the desktop app's session variables so each run is a plain CLI session.
    e = {k: v for k, v in os.environ.items() if not (k.startswith("CLAUDE") or k == "ANTHROPIC_BASE_URL")}
    py = Path(sys.executable).parent
    extra = [str(ROOT / "harness" / "bin"), str(py), str(py / "Scripts")]
    e["PATH"] = os.pathsep.join(extra + [e.get("PATH", "")])
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def done_ids() -> set[str]:
    path = RESULTS / "runs.jsonl"
    if not path.exists():
        return set()
    return {json.loads(line)["run_id"] for line in path.read_text().splitlines() if line.strip()}


def run_one(condition: str, task: str, rep: int, model: str, workroot: Path) -> dict:
    run_id = f"{condition}__{task}__r{rep}"
    work = workroot / run_id.replace("+", "_")
    if work.exists():
        shutil.rmtree(work, ignore_errors=True)
    if work.exists():  # Windows can leave read-only git files behind; use a fresh dir instead
        work = work.with_name(f"{work.name}_{int(time.time())}")
    shutil.copytree(ROOT / "variants" / condition, work)
    git(work, "init", "-q")
    git(work, "-c", "user.email=bench@local", "-c", "user.name=bench", "add", "-A")
    git(work, "-c", "user.email=bench@local", "-c", "user.name=bench", "commit", "-qm", "baseline")

    prompt = (ROOT / "tasks" / task / "prompt.md").read_text(encoding="utf-8") + SUFFIX
    mcp = work.parent / "empty-mcp.json"
    cmd = [
        shutil.which("claude") or "claude", "-p", prompt,
        "--model", model,
        "--output-format", "stream-json", "--verbose",
        "--setting-sources", "project",
        "--strict-mcp-config", "--mcp-config", str(mcp),
        "--no-session-persistence",
        "--permission-mode", "acceptEdits",
        "--allowedTools", "Bash", "Read", "Edit", "Write", "Glob", "Grep",
        "--tools", "Bash,Read,Edit,Write,Glob,Grep",
        "--max-budget-usd", "3",
    ]
    start = time.time()
    try:
        proc = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding="utf-8", env=env(), timeout=1500, stdin=subprocess.DEVNULL)
        raw, stderr = proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        raw, stderr = (exc.stdout or b"").decode() if isinstance(exc.stdout, bytes) else (exc.stdout or ""), "TIMEOUT"
    wall = time.time() - start
    (RESULTS / "raw").mkdir(parents=True, exist_ok=True)
    (RESULTS / "raw" / f"{run_id}.jsonl").write_text(raw or stderr, encoding="utf-8")
    meta, tools = {"is_error": True, "result": (stderr or raw or "")[-2000:]}, []
    for line in (raw or "").splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "result":
            meta = ev
        elif ev.get("type") == "assistant":
            for block in (ev.get("message") or {}).get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    tools.append((block.get("name"), block.get("input") or {}))
    bash_cmds = [str(i.get("command", "")) for n, i in tools if n == "Bash"]
    tool_stats = {
        "tool_calls": len(tools),
        "reads": sum(n == "Read" for n, _ in tools),
        "greps": sum(n in ("Grep", "Glob") for n, _ in tools) + sum(("grep" in c or "rg " in c) for c in bash_cmds),
        "graphify_calls": sum("graphify" in c for c in bash_cmds),
        "read_docs": sum(n == "Read" and str(i.get("file_path", "")).endswith(".md") for n, i in tools),
    }

    diff = subprocess.run(["git", "diff", "HEAD", "--", ".", ":(exclude)graphify-out"], cwd=work, capture_output=True, text=True, encoding="utf-8").stdout
    subprocess.run(["git", "add", "-N", "."], cwd=work, capture_output=True)
    diff = subprocess.run(["git", "diff", "HEAD", "--", ".", ":(exclude)graphify-out"], cwd=work, capture_output=True, text=True, encoding="utf-8").stdout
    (RESULTS / "diffs").mkdir(parents=True, exist_ok=True)
    (RESULTS / "diffs" / f"{run_id}.diff").write_text(diff, encoding="utf-8")

    scores = grade(work, task, ROOT / "variants" / condition)
    usage = meta.get("usage") or {}
    arm, _, graph = condition.partition("+")
    row = {
        "run_id": run_id, "arm": arm, "graph": bool(graph), "task": task, "rep": rep, "model": model,
        "is_error": meta.get("is_error", True), "result_text": (meta.get("result") or "")[-1500:],
        "cost_usd": meta.get("total_cost_usd"), "num_turns": meta.get("num_turns"),
        "duration_s": round(wall, 1),
        "input_tokens": usage.get("input_tokens", 0),
        "cache_creation_tokens": usage.get("cache_creation_input_tokens", 0),
        "cache_read_tokens": usage.get("cache_read_input_tokens", 0),
        "output_tokens": usage.get("output_tokens", 0),
        "permission_denials": len(meta.get("permission_denials") or []),
        **tool_stats,
        **scores,
    }
    shutil.rmtree(work, ignore_errors=True)
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--conditions", default=",".join(CONDITIONS))
    ap.add_argument("--tasks", default=",".join(TASKS))
    args = ap.parse_args()

    workroot = Path(tempfile.gettempdir()) / "context-ablation" / "runs"
    workroot.mkdir(parents=True, exist_ok=True)
    (workroot / "empty-mcp.json").write_text('{"mcpServers": {}}')
    RESULTS.mkdir(exist_ok=True)

    skip = done_ids()
    jobs = [
        (c, t, r)
        for r in range(1, args.reps + 1)
        for t in args.tasks.split(",")
        for c in args.conditions.split(",")
        if f"{c}__{t}__r{r}" not in skip
    ]
    print(f"{len(jobs)} runs to do ({len(skip)} already done)", flush=True)
    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        futures = {pool.submit(run_one, c, t, r, args.model, workroot): (c, t, r) for c, t, r in jobs}
        for fut in as_completed(futures):
            c, t, r = futures[fut]
            try:
                row = fut.result()
            except Exception as exc:  # keep the batch going; the cell is retried on the next invocation
                print(f"FAILED {c} {t} r{r}: {exc!r}", flush=True)
                continue
            with LOCK, open(RESULTS / "runs.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row) + "\n")
            print(
                f"{row['run_id']:45s} hidden {row['hidden_passed']}/{row['hidden_total']} "
                f"arch_viol {len(row['arch_violations'])} cost ${row['cost_usd'] or 0:.2f} err={row['is_error']}",
                flush=True,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
