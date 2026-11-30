# AI agent context ablation

Does more prose in a repo (markdown files, docstrings, inline comments) make a coding agent more accurate, less accurate, or just more expensive? And does an enforced rule beat a written one, as Lauren Tan argues in *All Code Is Slop (Except Mine)* and builds into [pstack](https://github.com/cursor/plugins/tree/main/pstack)? Does a [graphify](https://github.com/Graphify-Labs/graphify) knowledge graph change the answer?

This repo holds the whole experiment: the subject codebase, the four repo variants, the tasks and hidden tests, the harness, raw run logs, diffs, and results.

- Design and hypotheses: [docs/design.md](docs/design.md)
- Literature review: [docs/literature-review.md](docs/literature-review.md)
- Results: [results/REPORT.md](results/REPORT.md) (interpretation) and [results/summary.md](results/summary.md) (all numbers)
- Headline: stale docs cut the solve rate from 100% to 60%; accurate docs added ~46% input tokens for no accuracy gain; rules enforced as tests matched accurate docs at less than half the extra cost; a graphify graph added tokens without changing accuracy.

## Layout

```
base/                 subject codebase (shopcore), lean arm source of truth
overlays/documented/  accurate docstrings, comments, CLAUDE.md, docs/
overlays/enforced/    tests/test_architecture.py (rules as failing tests)
harness/build_variants.py  builds 8 conditions into variants/ (drifted arm = documented + DRIFTS)
tasks/Tn_*/           prompt.md + hidden test file per task
harness/validate_tasks.py  proves each hidden suite fails on base and passes with a reference fix
harness/run.py        runs one isolated headless Claude Code session per cell, grades it
harness/grade.py      hidden tests, regressions, architecture rules, diff and comment metrics
harness/analyze.py    summary tables, bootstrap CIs, charts
results/              runs.jsonl, raw/ session JSON, diffs/, summary.md, charts
```

## Reproduce

Needs Python 3.10+ with pytest, `graphify` on PATH, and a logged-in `claude` CLI.

```bash
python harness/validate_tasks.py
python harness/build_variants.py
python harness/run.py --reps 2 --parallel 4
python harness/analyze.py
```
