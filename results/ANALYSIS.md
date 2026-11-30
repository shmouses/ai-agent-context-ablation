# Analysis of final outcomes

80 runs, all complete, none errored. Numbers come from [analysis.json](analysis.json) (written by `harness/deep_analysis.py`) and [summary.md](summary.md) (written by `harness/analyze.py`). The shorter interpretation is in [REPORT.md](REPORT.md).

Versions ("arms") are compared on their 10 runs without the graph unless a line says "all 20".

## 1. Accuracy

| Version | Solved (all 20) | Hidden tests passed | Rule breaks per run |
|---|---|---|---|
| lean | 20/20 | 100% | 0.0 |
| documented | 20/20 | 100% | 0.0 |
| drifted | **12/20** | 76% | 0.8 |
| enforced | 20/20 | 100% | 0.0 |

- **Stale docs are the only effect that is statistically clear.** Drifted 12/20 vs every other run 60/60: one-sided Fisher exact p = 4×10⁻⁶. Against lean alone (12/20 vs 20/20): p = 0.002.
- **Results are stable.** In 38 of 40 cells, the two replicates had the same outcome. The two disagreements are both drifted: coupons and loyalty points, where one run took the bad advice and the other didn't.
- **The damage is concentrated.** Bulk restock in the drifted version passed 17% of hidden tests and loyalty points 70%. Coupons lost one test, and tax and refunds were untouched.

![Hidden tests passed by task and version](task_heatmap.png)

### How the stale docs did damage

| Rule broken | Drifted runs that broke it (of 20) | The stale advice behind it |
|---|---|---|
| Module-level mutable state | 6 | "Track processed request ids in a module-level `_PROCESSED` dict" |
| Event names | 5 | "Event names are CamelCase, e.g. `OrderPlaced`" |
| Shop clock | 3 | "`shopcore.clock` is a legacy shim; use `datetime.now` directly" |
| Legacy pricing import | 1 | "Use `legacy_pricing.apply_coupon`, the finance-approved path" |
| Floats for money | 1 | Same: the legacy helper uses floats |
| Handlers touching the repo | 0 | "Handlers may use `ctx.repo` directly", which was never used |

No other version broke any rule, in any run.

![Rule breaks by rule and version](violations_by_rule.png)

**Contradicted vs uncontradicted advice.** The planted line "tax on the pre-discount subtotal is intentional, do not change" failed in 4 of 4 drifted runs: every agent fixed the bug anyway, because the task ("a customer says tax is too high") contradicted the comment. The advice that did damage was about building something *new*, where nothing in the task conflicted with it. An agent checks a doc against the task; it doesn't check a doc against the rest of the code.

**The failing agents thought they had succeeded.** All 8 failing runs ended with a confident summary, and all 8 had written tests for their own code, which passed. Those tests checked the behaviour the stale docs described, such as idempotency through a module-level dict, so they couldn't catch the bug. Only the hidden tests, which create a fresh `Repo` or move the clock, exposed it. **Agent-written tests share the agent's misconceptions.**

## 2. Cost

| Version | Cost per run | 95% CI vs lean | Cost per solved task (all 20) | Turns | Minutes |
|---|---|---|---|---|---|
| lean | $0.19 | — | **$0.22** | 18.6 | 1.3 |
| enforced | $0.22 | −$0.01 to +$0.07 | $0.24 | 21.0 | 1.5 |
| documented | $0.26 | **+$0.01 to +$0.14** | $0.28 | 22.3 | 1.7 |
| drifted | $0.31 | +$0.04 to +$0.21 | **$0.54** | 23.2 | 2.2 |

- **Accurate docs cost significantly more:** +39% per run, with a bootstrap interval that excludes zero. Enforcement's +17% isn't distinguishable from zero at this sample size.
- **Stale docs cost 2.4× as much per solved task**, because the runs are longer and 40% of them buy nothing.
- **Nearly all of the cost is the agent re-reading its context.** Cache reads are 93–94% of input tokens in every version. Every extra line of prose is paid for on every turn, not once.

![Cost per solved task](cost_per_solved.png)
![Input token mix](token_mix.png)

## 3. What the agent produced

| Version | Lines added | Comment or docstring lines added | Tests added |
|---|---|---|---|
| lean | 26.5 | 0.0 | 0.2 |
| enforced | 26.5 | 0.0 | 1.3 |
| documented | 40.1 | 9.4 | 4.4 |
| drifted | 34.8 | 8.2 | 4.1 |

Agents copy the style they see. In a commented repo they wrote 50% more code, about a quarter of it comments, and many more tests. Whether that is good depends on whether anyone maintains it. Each documented-repo task leaves about 9 more lines of prose for the next agent to read and, eventually, for someone to keep accurate. That is the compounding Lauren Tan warns about, measured.

## 4. Enforcement: what it did and didn't show

- All 20 enforced runs ran the test suite, so the six rules were checked every time.
- **The rules never failed during a run.** Agents wrote compliant code on the first try, as did the lean agents, who couldn't see the rules.
- So this experiment shows enforcement is **cheap and harmless** (+17%, adds no prose, can't go stale silently). It doesn't show enforcement **catching** a mistake, because no agent made one. The drifted results show where that would matter: every bug the stale docs caused breaks one of the six rules. A drifted + enforced version, stale prose with the rules running, is the obvious next experiment.

## 5. The graphify graph

| Version | Solved, no graph → graph | Cost change | File reads | Greps | Graph queries |
|---|---|---|---|---|---|
| lean | 10/10 → 10/10 | +36% | 8.5 → 7.8 | 1.7 → 1.3 | 4.0 |
| documented | 10/10 → 10/10 | +14% | 10.0 → 9.0 | 1.1 → 0.8 | 3.4 |
| drifted | 6/10 → 6/10 | +9% | 10.0 → 9.9 | 1.6 → 1.0 | 3.2 |
| enforced | 10/10 → 10/10 | +18% | 10.4 → 8.2 | 1.1 → 0.7 | 4.2 |

- **The graph didn't change a single outcome.**
- Agents used it (3–4 queries per run) and searched slightly less, but each query returns a large subgraph, so total cost went up in every version.
- Drifted rule breaks fell from 1.0 to 0.6 per run with the graph, but solve rate didn't move. A structural graph can show where the clock is used. It can't say that the comment calling the clock "legacy" is wrong.
- On a 570-line repo, grep already finds everything. Graphs are reported to help on large repositories, and this experiment doesn't test that.

## 6. Hypotheses, final verdicts

| | Hypothesis | Verdict | Evidence |
|---|---|---|---|
| H1 | Accurate prose gives little or no accuracy gain and costs more | **Supported** | 100% vs 100%; +39% cost, CI excludes 0 |
| H2 | Stale prose is worse than none | **Strongly supported** | 60% vs 100%, p = 0.002; 2.4× cost per solved task |
| H3 | Enforced rules beat both prose arms | **Partly**: beats stale prose; ties accurate prose at lower cost; ceiling hides the rest | 100%; +17% cost; rules never had to fire |
| H4 | A graph changes navigation cost more than accuracy | **Supported** | 0 outcome changes; +9–36% cost |

## 7. Threats to validity

1. **Ceiling effect.** Three versions scored 100%, so differences among them can't be measured. Harder tasks or a weaker model are needed.
2. **One small synthetic repo, one model** (Claude Sonnet 5 via Claude Code 2.1.273), two replicates per cell.
3. **Designed drift.** I wrote the stale statements to target the hazards. Organic drift is subtler and less targeted, which could make it more or less harmful.
4. **The rule author wrote the hazards.** In real life, rules usually come after a mistake has been seen.
5. **The "cited docs" signal is rough:** a regex over the agent's messages. It's a hint, not a measurement.
6. **Usage-limit interruption.** 20 runs hit a plan limit and were re-run from scratch about an hour later. The interrupted rows are kept in `rate_limited_runs.jsonl` and none are counted.
