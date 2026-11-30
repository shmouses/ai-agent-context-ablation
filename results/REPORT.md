# Results report

80 headless Claude Code sessions (Sonnet 5, `claude -p`), 29 November 2026. 4 repo arms × with/without a graphify graph × 5 tasks × 2 replicates. Raw numbers: [summary.md](summary.md). Every run's diff is in `diffs/` and its full tool-call stream is in `raw/`.

## Headline

| Arm | Solved | Input tokens vs lean | Cost vs lean | Comment lines the agent added |
|---|---|---|---|---|
| lean (no prose) | 20/20 | baseline (313k) | baseline ($0.19) | 0.0 |
| documented (accurate prose) | 20/20 | +46% | +39% | 9.4 |
| drifted (stale prose) | **12/20** | +67% | +63% | 8.2 |
| enforced (rules as tests) | 20/20 | +12% | +17% | 0.0 |

"Solved" pools the graph and no-graph runs (20 per arm). Token, cost and comment columns compare the no-graph runs (10 each). Drifted vs lean: −40 points, bootstrap 95% CI [−60, −20]. The other arms' differences are zero.

## Hypotheses

**H1: accurate prose buys no accuracy and costs tokens. Supported.** Documented solved exactly as often as lean (100% vs 100%). It cost 46% more input tokens and 39% more money per run. Agents in documented repos also wrote more: 9.4 comment or docstring lines per run against 0 in lean, and 4.4 new tests against 0.2. Prose begets prose, which is the "slop compounds" mechanism Lauren Tan describes.

**H2: stale prose is worse than no prose. Strongly supported.** Drifted was the only arm that failed: 60% solved, with the trap hit in 40% of runs. The failures are the docs' bad advice, followed:

| Task | Drifted runs solved | What the agent copied from the stale docs |
|---|---|---|
| T4 bulk restock | 0/4 | Module-level `_PROCESSED` idempotency dict (4/4), CamelCase event name (3/4) |
| T5 loyalty | 1/4 | `datetime.now()` instead of the shop clock (3/4), module-level state (2/4) |
| T1 coupons | 3/4 | The "finance-approved" legacy float helper (1/4), off by a half cent |
| T3 refunds | 4/4 | Hidden tests passed, but CamelCase events were used (2/4) |
| T2 tax bug | 4/4 | Nothing: all four overrode the "intentional, do not change" comment |

T2 is the interesting exception. When the task *directly contradicts* a comment ("customer says tax is too high"), Sonnet sided with the task and also fixed the docs. When the stale doc is *advice about how to build something new* (T4, T5), Sonnet followed it. The docs hurt most where the agent had no reason to doubt them.

**H3: enforced rules beat prose. Partly supported; ceiling effect.** Enforced solved 100% at only +17% cost. That makes it the cheapest arm with any guidance. Lean also solved 100%, though. On this small, clean codebase Sonnet inferred the conventions from code alone, so the experiment can't show enforcement *preventing* a mistake that lean made. What it does show: enforcement gave the same safety as accurate docs at less than half the extra cost, added no comment slop, and every enforced run ran the test suite. Enforcement doesn't decay the way prose does: a rule that falls out of date fails loudly instead of misleading quietly.

**H4: a graph changes navigation more than accuracy. Supported, with a twist.** The graph never changed solve rates (graph vs no graph: +0%, CI [−12, +12]). Agents did use it, about 4 `graphify` queries per run, but file reads barely fell (8.5→7.8 in lean), so the queries were mostly *added* work. Input tokens rose in every arm: +50% lean, +17% documented, +9% drifted, +41% enforced. On drifted repos the graph cut average rule violations from 1.0 to 0.6, but it didn't rescue the trap tasks (T4 0/2 either way). An AST graph shows structure, not intent, so it can't contradict a wrong comment.

## What this means

1. **Wrong documentation is the expensive failure.** Missing docs cost nothing here; stale docs cost 40 points of solve rate. If you won't maintain prose, delete it.
2. **Accurate prose is mostly a tax on a codebase the agent can already read.** It may pay off in larger or less conventional repos (see the ETH and RepoGraph results), but it has to clear a ~40% token premium.
3. **Encode conventions as checks, not paragraphs.** Same outcome as accurate docs, cheaper, and it fails loudly when it's wrong.
4. **Don't add a code graph to a small repo expecting accuracy.** It adds tokens.

## Limits

- One ~570-line synthetic Python repo; one model; 2 replicates per cell. The drifted effect is large enough to clear the noise. The zero effects mean "no effect detectable at n=20", not "no effect".
- Ceiling: three arms hit 100%, which hides any difference between them. Harder tasks or a weaker model would separate lean, documented and enforced.
- The drift was designed. Real drift is subtler and more varied.
- The first batch hit a plan usage limit after 59 runs. The 20 affected rows are kept in `rate_limited_runs.jsonl`; those cells were re-run from scratch, and no partial run is counted.
