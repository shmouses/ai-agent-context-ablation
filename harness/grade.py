"""Grade one finished run directory.

Metrics:
  hidden_passed / hidden_total   task tests the agent never saw
  regress_passed / regress_total the original visible tests, restored from base/
  arch_violations                which of the 6 codebase rules the final code breaks
                                 (same checks as the enforced arm's test, run on every arm)
  comment_delta                  comment + docstring lines added to shopcore/
  loc_added / loc_removed        diff size in shopcore/
  tests_added                    new test functions the agent wrote
"""
from __future__ import annotations

import ast
import io
import re
import shutil
import subprocess
import sys
import tokenize
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = [
    "test_no_legacy_pricing_imports",
    "test_no_floats_for_money",
    "test_time_comes_from_shop_clock",
    "test_api_handlers_do_not_touch_repo",
    "test_events_are_constants_with_dotted_names",
    "test_no_module_level_mutable_state",
]


def _pytest(cwd: Path, target: str, junit: Path) -> dict[str, str]:
    subprocess.run(
        [sys.executable, "-m", "pytest", target, "-q", "-p", "no:cacheprovider", f"--junitxml={junit}"],
        cwd=cwd, capture_output=True, text=True, timeout=300,
    )
    outcomes: dict[str, str] = {}
    if not junit.exists():
        return outcomes
    for case in ET.parse(junit).getroot().iter("testcase"):
        name = case.get("name", "")
        failed = any(child.tag in ("failure", "error") for child in case)
        skipped = any(child.tag == "skipped" for child in case)
        outcomes[name] = "skipped" if skipped else ("failed" if failed else "passed")
    return outcomes


def comment_lines(src: str) -> int:
    count = 0
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.COMMENT:
                count += 1
        tree = ast.parse(src)
    except (SyntaxError, tokenize.TokenError):
        return 0
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            doc = ast.get_docstring(node, clean=False)
            if doc:
                count += doc.count("\n") + 1
    return count


def _tree_comments(pkg: Path) -> int:
    return sum(comment_lines(p.read_text(encoding="utf-8", errors="replace")) for p in pkg.glob("*.py"))


def _test_functions(tests: Path) -> int:
    n = 0
    for p in tests.rglob("test_*.py"):
        if "_grader" in p.parts:
            continue
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        n += sum(1 for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"))
    return n


def grade(workdir: Path, task: str, baseline: Path) -> dict:
    grader = workdir / "tests" / "_grader"
    if grader.exists():
        shutil.rmtree(grader)
    grader.mkdir(parents=True)
    for f in (ROOT / "tasks" / task).glob("test_hidden_*.py"):
        shutil.copy(f, grader / f.name)
    for f in ("test_money.py", "test_orders.py"):
        shutil.copy(ROOT / "base" / "tests" / f, grader / f"test_regress_{f[5:]}")
    rules = (ROOT / "overlays" / "enforced" / "tests" / "test_architecture.py").read_text(encoding="utf-8")
    (grader / "test_rules_arch.py").write_text(rules.replace("parents[1]", "parents[2]"), encoding="utf-8")

    hidden = _pytest(workdir, "tests/_grader/" + next((ROOT / "tasks" / task).glob("test_hidden_*.py")).name, grader / "h.xml")
    regress = {}
    for f in ("test_regress_money.py", "test_regress_orders.py"):
        regress.update(_pytest(workdir, f"tests/_grader/{f}", grader / f"{f}.xml"))
    arch = _pytest(workdir, "tests/_grader/test_rules_arch.py", grader / "a.xml")

    diff = subprocess.run(["git", "diff", "--numstat", "HEAD", "--", "shopcore"], cwd=workdir, capture_output=True, text=True).stdout
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "--", "shopcore"], cwd=workdir, capture_output=True, text=True).stdout.split()
    added = removed = 0
    for line in diff.splitlines():
        a, r, _ = line.split("\t", 2)
        if a != "-":
            added += int(a)
            removed += int(r)
    for rel in untracked:
        if rel.endswith(".py"):
            added += len((workdir / rel).read_text(encoding="utf-8", errors="replace").splitlines())

    shutil.rmtree(grader)
    return {
        "hidden_passed": sum(v == "passed" for v in hidden.values()),
        "hidden_total": len(list(_hidden_names(task))) or len(hidden),
        "hidden_detail": hidden,
        "regress_passed": sum(v == "passed" for v in regress.values()),
        "regress_total": 11,
        "arch_violations": [r for r in RULES if arch.get(r) != "passed"],
        "comment_delta": _tree_comments(workdir / "shopcore") - _tree_comments(baseline / "shopcore"),
        "loc_added": added,
        "loc_removed": removed,
        "tests_added": _test_functions(workdir / "tests") - _test_functions(baseline / "tests"),
    }


def _hidden_names(task: str):
    for f in (ROOT / "tasks" / task).glob("test_hidden_*.py"):
        yield from re.findall(r"^def (test_\w+)", f.read_text(), flags=re.M)
