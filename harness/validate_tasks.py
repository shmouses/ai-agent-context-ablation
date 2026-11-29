"""Prove every hidden suite fails on the base app and passes with its reference solution."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness"))
from reference_solutions import SOLUTIONS  # noqa: E402


def run_hidden(app: Path, task: str) -> int:
    hidden = app / "tests" / "hidden"
    hidden.mkdir(exist_ok=True)
    for f in (ROOT / "tasks" / task).glob("test_hidden_*.py"):
        shutil.copy(f, hidden / f.name)
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=app, capture_output=True, text=True)
    return proc.returncode


def main() -> int:
    ok = True
    for task, edits in SOLUTIONS.items():
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base"
            shutil.copytree(ROOT / "base", base)
            base_rc = run_hidden(base, task)
            ref = Path(tmp) / "ref"
            shutil.copytree(ROOT / "base", ref)
            for rel, old, new in edits:
                path = ref / rel
                text = path.read_text()
                if old not in text:
                    raise SystemExit(f"{task}: anchor not found in {rel}: {old[:60]!r}")
                path.write_text(text.replace(old, new, 1))
            ref_rc = run_hidden(ref, task)
        verdict = "OK" if base_rc != 0 and ref_rc == 0 else "BROKEN"
        ok &= verdict == "OK"
        print(f"{task:18s} base_fails={base_rc != 0} reference_passes={ref_rc == 0} {verdict}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
