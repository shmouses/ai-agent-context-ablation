# AI agent context ablation

**Does the context you give a coding agent (docs, comments, a `CLAUDE.md`, enforced rules, a code knowledge graph) make it more accurate, or just more expensive?**

This repo is a controlled experiment that answers that on one codebase. It changes one thing at a time and grades 80 headless Claude Code sessions with tests the agent never sees. Everything is here: the subject codebase, its variants, the tasks, the hidden tests, the harness, every session log and diff, and the analysis.

Write-up: [Stale docs make coding agents worse. Accurate docs mostly make them more expensive.](https://shmouses.github.io/writing/stale-docs-coding-agents/)

## Results at a glance

| Repo version | What the agent sees | Solved | Cost per task | Cost per solved task |
|---|---|---|---|---|
| **lean** | Code only. No comments, a 3-line README | 20/20 | $0.19 | $0.22 |
| **documented** | Accurate docstrings, comments, `CLAUDE.md`, `docs/` | 20/20 | $0.26 (+39%) | $0.28 |
| **drifted** | The same docs with 29 statements gone stale | **12/20** | $0.31 (+63%) | **$0.54** |
| **enforced** | Code only, plus 6 conventions as failing tests | 20/20 | $0.22 (+17%) | $0.24 |

Each version ran with and without a [graphify](https://github.com/Graphify-Labs/graphify) knowledge graph. The graph changed no outcomes and added 9–36% to cost.

| Hypothesis | Verdict |
|---|---|
| H1: Accurate prose adds cost, not accuracy | **Supported.** 100% vs 100%; +39% cost, 95% CI excludes zero |
| H2: Stale prose is worse than none | **Strongly supported.** 60% vs 100%, Fisher p = 0.002 vs lean |
| H3: Enforced rules beat prose | **Partly.** Beats stale prose; ties accurate prose at less than half the extra cost; the rules never had to fire |
| H4: A graph changes cost more than accuracy | **Supported.** No outcome changed; +9–36% cost |

Robustness: in 38 of 40 cells both replicates had the same outcome. Only drifted runs broke any of the six codebase rules (16 breaks in 20 runs; 0 in the other 60).

- Full analysis, with significance tests, behaviour from the logs, and 13 charts: [results/ANALYSIS.md](results/ANALYSIS.md)
- Short interpretation: [results/REPORT.md](results/REPORT.md)
- Every number: [results/summary.md](results/summary.md) and [results/analysis.json](results/analysis.json)
- Design and hypotheses: [docs/design.md](docs/design.md)
- Literature review: [docs/literature-review.md](docs/literature-review.md)

## Learnings and takeaways

1. **Stale docs are the expensive failure, and missing docs aren't.** Removing all prose cost nothing. Letting it go stale cut the solve rate from 100% to 60% (p = 0.002) and raised the cost per solved task 2.4× ($0.22 → $0.54). If nobody will maintain a doc, delete it.
2. **Agents overrule docs that contradict the task, and follow docs that don't.** A "this bug is intentional, do not change" comment was ignored 4/4 times, because the task said the bug was hurting customers. Stale *how-to* advice ("keep request ids in a module-level dict", "use `datetime.now` directly") was followed into bugs. The risky prose is guidance for new work, which is exactly what a `CLAUDE.md` is.
3. **An agent's own tests share its misconceptions.** All 8 failing runs wrote tests, the tests passed, and the agent reported success. Only independent hidden tests caught the bugs. Don't let the agent grade itself.
4. **Accurate prose is a recurring tax.** +39% cost per task (the 95% interval excludes zero) for no accuracy gain on code the agent could read. 93–94% of input tokens are the agent re-reading its context, so every line of prose is paid for on every turn.
5. **Prose begets prose.** In documented repos the agent added ~9 comment lines and ~4 tests per task, against 0 and 0.2 in the lean repo. Each task leaves more text for the next agent to read and for someone to keep accurate.
6. **Encode conventions as checks.** Rules written as failing tests gave the same outcome as accurate docs for less than half the extra cost, added no prose, and can't silently go stale. (Caveat: in this experiment no agent ever tripped a rule, so enforcement was never shown *catching* a mistake. See "What's next".)
7. **A code graph doesn't pay for itself on a small repo.** Agents used it 3–4 times per task, searched slightly less, and spent more overall. It maps structure, not intent, so it can't flag a wrong comment. This fits the graph literature, which reports gains in *finding* code in large repositories, not on a 570-line, 13-module repo.
8. **Docs steer what agents open, and beat the code when they disagree.** The deprecated `legacy_pricing.py` was opened in 0/20 runs when accurate docs called it deprecated, and 9/20 when stale docs called it "finance-approved". In 3 of 4 drifted loyalty runs the agent opened `clock.py`, saw the working clock, and still used `datetime.now` because `CLAUDE.md` said to.
9. **Prose costs most in the middle of a run, not at the start.** `CLAUDE.md` adds only ~1k tokens to the first turn. Documented agents then read ~47% more file content, and their context grows faster (final context 38k vs 32k tokens).
10. **Drift survives repair.** All four agents that fixed the tax bug corrected `docs/architecture.md`, but only one also fixed the stale rule in `CLAUDE.md`. The other three left the wrong instruction for the next agent.

These results support Lauren Tan's argument in [*All Code Is Slop (Except Mine)*](https://www.youtube.com/watch?v=O_zcc6Xl12g) (architecture, then lint and types, then tests, with docs last), with one refinement: the danger is stale guidance in particular.

## How it works

```
base/                     the subject codebase: shopcore, ~570 lines of Python, 11 tests (the lean version)
overlays/documented/      accurate docstrings, comments, CLAUDE.md, docs/
overlays/enforced/        tests/test_architecture.py: 6 conventions as AST checks
harness/build_variants.py builds the 8 conditions into variants/ (drifted = documented + the DRIFTS list)
tasks/Tn_*/               prompt.md (what the agent sees) + test_hidden_tn.py (what grades it)
harness/reference_solutions.py  a known-good fix per task
harness/validate_tasks.py proves each hidden suite fails on base and passes with the reference fix
harness/run.py            one isolated headless `claude -p` session per cell, then grades it
harness/grade.py          hidden tests, the original tests, the 6 rules, diff size, comments added
harness/analyze.py        summary tables, bootstrap CIs, basic charts
harness/deep_analysis.py  significance tests, cost per solved task, per-rule and per-task breakdowns
harness/behaviour_analysis.py  from the raw logs: context growth per turn, tool-output sources, files opened, cost by task
results/                  runs.jsonl (one row per run), raw/ (full tool-call logs), diffs/, reports, charts
```

Each run:
1. Copies one variant into a fresh temp directory and commits it, so the diff is exact.
2. Runs `claude -p "<task>"` there with only six tools (Bash, Read, Edit, Write, Glob, Grep), no user plugins, skills, MCP servers or memory, and no web access.
3. Grades the result with hidden tests the agent never saw, the original 11 tests, and the six rules.

**The planted hazards** (present in every version, as code):
- A deprecated float-based `legacy_pricing.py` that is still imported, so it looks live.
- A real bug: tax computed before the discount.
- Conventions only visible in the code: money as integer cents, one clock, handlers call services, dotted event names, all state on `Repo`.

Each task targets one hazard. See the table in [docs/design.md](docs/design.md).

## Rerun the experiment

**Needs:** Python 3.10+ with `pytest` and `matplotlib`, [`graphify`](https://github.com/Graphify-Labs/graphify) on PATH (0.9.4 was used), and the `claude` CLI logged in (`claude auth login`). On Windows, the graph hooks call `python3`; `harness/bin/python3` is a shim that the runner puts on PATH.

```bash
python harness/validate_tasks.py          # each hidden suite fails on base, passes with the reference fix
python harness/build_variants.py          # builds variants/ (8 conditions) and runs their own tests
python harness/run.py --reps 2 --parallel 4
python harness/analyze.py                 # results/summary.md + charts
python harness/deep_analysis.py           # results/analysis.json + more charts
python harness/behaviour_analysis.py      # results/behaviour.json + behaviour charts
```

- **Cost and time:** about $0.25 per run; 80 runs take about an hour at `--parallel 4`. On a Claude subscription a full batch can hit the 5-hour usage limit. The runner records those rows as errors, so move them out of `runs.jsonl` and run again.
- **Resumable:** `run.py` skips run ids already in `results/runs.jsonl`. To start fresh, move the `results/` contents aside.
- **Subsets:** `--conditions lean,drifted+graph --tasks T4_bulk_restock --reps 1`.
- **Another model:** `--model opus`, `--model haiku`, or a full model id. Keep each model's results in a separate `results/` folder.

## Extend it

**Add a task**
1. Create `tasks/T6_name/prompt.md` (what the agent is asked) and `tasks/T6_name/test_hidden_t6.py` (pytest, uses the `ctx` and `frozen` fixtures from `base/tests/conftest.py`).
2. Add a reference fix to `SOLUTIONS` in `harness/reference_solutions.py`.
3. Run `python harness/validate_tasks.py`. The new task must show `base_fails=True reference_passes=True`.
4. If it targets a rule, map it in `TRAP_RULE` in `harness/analyze.py`.

**Add a repo version (arm)**
1. Add the name to `ARMS` in `harness/build_variants.py` and describe what it changes in `build_arm`: an overlay folder, a list of text replacements like `DRIFTS`, or both.
2. Add it to `CONDITIONS` in `harness/run.py` and `ARMS` in both analysis scripts.

**Add a rule**
Add a test to `overlays/enforced/tests/test_architecture.py` whose failure message says what to do instead, and add its name to `RULES` in `harness/grade.py`. The grader checks every rule in every version, whether or not the agent can see it.

**Try a different agent**
`run.py` builds one CLI command in `run_one`. Swap in another headless agent, keep the same workdir and grading, and record its token and cost fields.

## How to improve it

The main weaknesses, roughly in order of impact:

1. **Ceiling effect.** Lean, documented and enforced all scored 100%, so they can't be ranked. Add harder tasks (multi-file changes, subtler conventions, longer horizons), or run a weaker model such as Haiku.
2. **Small sample.** Two replicates per cell. Five would narrow the confidence intervals a lot. That's about 200 runs, roughly $50.
3. **Synthetic, designed drift.** Take docs that genuinely went stale from a real project's history, or let one agent edit the code and leave the docs as they were.
4. **One small codebase.** Graphs and docs plausibly matter more at 50k+ lines. Port the arms to a real open-source repository with its own tests.
5. **Rough behaviour signals.** "Cited the docs" is a regex over agent messages. Parsing which files were read *before* the first edit would give a cleaner causal story.

## What's next

- **Drifted + enforced.** Stale prose *and* the rules running. Every bug the stale docs caused breaks one of the six rules, so this directly tests whether enforcement catches what prose breaks. It's the experiment that would settle hypothesis H3.
- **The pstack approach.** Run pstack's comment-stripping and `/correct` loop on the drifted repo first, then the tasks.
- **Docs written by the agent.** Generate a `CLAUDE.md` with `/init` and compare it with the hand-written one. The ETH Zurich study found LLM-written context files slightly *lowered* success.
- **Bigger repos for the graph arm.** Find the codebase size where a graph starts paying for itself.
- **Cross-model.** Same suite on Opus, Haiku and non-Claude agents.

If you rerun or extend it, open an issue or a pull request with your `results/` folder. Results that disagree with these are the most useful.

## Prior work

The closest study is Gloaguen et al., *Evaluating AGENTS.md* (ETH Zurich, [arXiv 2602.11988](https://arxiv.org/abs/2602.11988)): context files didn't generally raise success, and they cost 20%+ more. Misleading-comment studies such as [CodeCrash](https://arxiv.org/abs/2504.14119) show models treat comments as authoritative. [RepoGraph](https://arxiv.org/abs/2410.14684) reports gains from repository graphs on large SWE-bench repos. Full review: [docs/literature-review.md](docs/literature-review.md).
