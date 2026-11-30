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

**Contradicted vs uncontradicted advice.** The planted line "tax on the pre-discount subtotal is intentional, do not change" failed in 4 of 4 drifted runs: every agent fixed the bug anyway, because the task ("a customer says tax is too high") contradicted the comment. The advice that did damage was about building something *new*, where nothing in the task conflicted with it. An agent checks a doc against the task; it doesn't check a doc against the rest of the code. The repair was also partial: all four tax-fixing agents corrected `docs/architecture.md`, but only one also fixed the stale rule in `CLAUDE.md`, so three left the wrong instruction for the next agent.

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

### Why the graph raised cost: where the tokens went

From the tool results recorded in the logs ([behaviour.json](behaviour.json), `harness/behaviour_analysis.py`):

| Version | Graph output per run | Fewer file-read chars with graph | Extra turns with graph | Added to the first turn |
|---|---|---|---|---|
| lean | 7.6k chars | −1.9k | +3.3 | +444 tokens |
| documented | 6.8k chars | −2.0k | +1.2 | +289 tokens |
| drifted | 5.6k chars | −0.8k | +0.5 | +290 tokens |
| enforced | 9.0k chars | −6.7k | +3.4 | +444 tokens |

The graph replaced some file reading, but each query returned 3–4 times more text than it saved. That text then stays in the context and is re-read on every later turn. The `CLAUDE.md` section and hooks graphify installs add only ~300–450 tokens up front, so the overhead is the queries, not the setup.

![Tool output by source](tool_output.png)

### How this compares with the graph literature

The papers and this experiment don't actually disagree. They measure different things.

- **What the papers measure:** finding the right code in big repositories. [RepoGraph](https://arxiv.org/abs/2410.14684) (ICLR 2025) reports gains on SWE-bench Lite, whose repos have hundreds of files, and argues that agents without a global view fixate on local files. 2026 work such as [RPG-Encoder](https://arxiv.org/abs/2602.02084) and [LARGER](https://arxiv.org/abs/2605.16352) also reports *localization* gains on SWE-bench Verified and Live.
- **What this experiment measures:** whether the agent follows the codebase's conventions in a 570-line, 13-module repo, where locating the code takes one `ls`. The graph had nothing to find.
- **Token savings are the weakest claim in the literature.** graphify's "71.5× fewer tokens" is self-reported on one corpus (see [the literature review](../docs/literature-review.md)). A 2026 report on [engineering reliable coding agents](https://arxiv.org/abs/2608.13867) cautions that serializing a graph to text loses structure, and that retrieval gains are often misattributed when localization, context and patch generation aren't evaluated separately. [TokenEconomizer](https://arxiv.org/abs/2610.22732) treats structural context tools (Aider's repo map, Serena) as one fixed strategy among several, not a guaranteed saving.
- **What an AST graph can't do:** encode intent. Every failure here came from wrong *instructions*, and a call graph doesn't contain instructions.

Expectation for a follow-up: a graph pays off once finding the code becomes the hard part, in large repos or cross-module changes. Rerunning the graph arms on a real 50k+ line repository would test that.

## 6. How agents spent their turns

All from recorded events: per-turn token usage reported by Claude Code, tool calls, and tool-result sizes. Tool-output tokens are estimated as characters ÷ 4 and are labelled as an estimate where used.

### Context grows faster with prose

| Condition | Context on turn 1 | Context on the last turn | Calls before first edit |
|---|---|---|---|
| lean | 17.7k | 31.9k | 10.8 |
| enforced | 17.7k | 36.0k | 12.5 |
| documented | 18.8k | 38.4k | 11.6 |
| drifted | 18.8k | 41.2k | 12.0 |
| *+ graph (range across versions)* | *+0.3–0.4k* | *+3.6–6.8k* | *−0.8 to +2.2* |

- About 17.7k tokens of every first turn are Claude Code's own system prompt and tool definitions, the same in every version.
- The docs add only ~1.1k tokens up front (`CLAUDE.md` is loaded automatically). **The cost of prose comes later:** documented agents read ~47% more file content (21.5k vs 14.7k chars per run) and take more turns, so the context they carry grows faster.
- Enforced agents also read more (21.2k chars) because they open `tests/test_architecture.py`, but they finish with less context than the documented ones.

![Context growth per turn](context_growth.png)
![First-turn context](start_context.png)

### Docs steer what agents open, in both directions

| Version | Opened a `.md` doc | Opened `legacy_pricing.py` | Opened `clock.py` |
|---|---|---|---|
| lean | 1/20 | 4/20 | 4/20 |
| documented | 11/20 | **0/20** | 5/20 |
| drifted | 14/20 | **9/20** | 5/20 |
| enforced | 1/20 | 4/20 | 4/20 |

The same module was opened 0 times when accurate docs called it deprecated, and 9 times when stale docs called it "finance-approved". Docs act as a navigation prior: agents go where the prose points.

### Reading the code didn't override the docs

In all 4 drifted loyalty-points runs the agent opened `clock.py`, so it saw the real, working shop clock. In 3 of the 4 it still called `datetime.now`, because the drifted `CLAUDE.md` said `shopcore.clock` was a legacy shim. **When the docs and the code disagreed, the docs won.**

### Cost by task

![Cost by task and condition](cost_heatmap.png)

- **Coupons is the most expensive task in both prose versions** ($0.38–0.45 per run, against $0.25–0.34 in lean and enforced). It's the task the docs say the most about: money rules and the legacy helper.
- **Drifted loyalty points is the single most expensive cell** ($0.47).
- **The failing bulk-restock runs were cheap** ($0.16–0.24, below the median). They confidently built the wrong thing quickly.

Every run is plotted below. Failed runs span the whole range, from 15 turns and $0.16 to the most expensive run of the experiment (38 turns, $0.64). **Failure isn't visible from cost or effort.**

![Cost vs turns](cost_vs_turns.png)

### Testing behaviour

Agents ran the test suite 1.3–1.8 times per run in every condition. Running tests didn't separate success from failure: the failing runs tested too, and passed their own tests.

## 7. Hypotheses, final verdicts

| | Hypothesis | Verdict | Evidence |
|---|---|---|---|
| H1 | Accurate prose gives little or no accuracy gain and costs more | **Supported** | 100% vs 100%; +39% cost, CI excludes 0 |
| H2 | Stale prose is worse than none | **Strongly supported** | 60% vs 100%, p = 0.002; 2.4× cost per solved task |
| H3 | Enforced rules beat both prose arms | **Partly**: beats stale prose; ties accurate prose at lower cost; ceiling hides the rest | 100%; +17% cost; rules never had to fire |
| H4 | A graph changes navigation cost more than accuracy | **Supported** | 0 outcome changes; +9–36% cost |

## 8. Threats to validity

1. **Ceiling effect.** Three versions scored 100%, so differences among them can't be measured. Harder tasks or a weaker model are needed.
2. **One small synthetic repo, one model** (Claude Sonnet 5 via Claude Code 2.1.273), two replicates per cell.
3. **Designed drift.** I wrote the stale statements to target the hazards. Organic drift is subtler and less targeted, which could make it more or less harmful.
4. **The rule author wrote the hazards.** In real life, rules usually come after a mistake has been seen.
5. **The "cited docs" signal is rough:** a regex over the agent's messages. It's a hint, not a measurement.
6. **Usage-limit interruption.** 20 runs hit a plan limit and were re-run from scratch about an hour later. The interrupted rows are kept in `rate_limited_runs.jsonl` and none are counted.
