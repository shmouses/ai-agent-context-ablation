# Experiment design

## Claim under test

Lauren Tan (poteto), author of the [pstack](https://github.com/cursor/plugins/tree/main/pstack) plugin, argues in [*All Code Is Slop (Except Mine)*](https://www.youtube.com/watch?v=O_zcc6Xl12g) that trust in agent-written code comes from the environment, not from prose. Her ordering of investments, most valuable first: architecture, then lint/types, then runtime verification, then natural-language rules and docs. She also argues that comments and markdown often turn into slop that agents copy and use to justify bad code. pstack puts this into practice: a `no-comments` skill, a "Comment Sicko" agent that deletes comments, and a `/correct` skill that "fixes each [mistake class] at the highest level that works (architecture, then types, lint, and ci, then tests, with docs last)".

Testable form:

1. **H1:** Accurate prose (docstrings, inline comments, CLAUDE.md, docs/) gives little or no accuracy gain over the same lean code, and costs more tokens.
2. **H2:** Stale prose (the realistic end state of docs nobody maintains) makes outcomes *worse* than no prose.
3. **H3:** The same conventions *enforced* as failing tests with instructive messages beat both prose arms.
4. **H4:** A graphify knowledge graph changes navigation cost (tokens, turns) more than it changes accuracy on a small repo.

## Subject codebase

`base/` is `shopcore`, a ~570-line Python order/pricing/inventory core with 11 passing tests. It contains realistic, *code-level* hazards in every arm:

- `legacy_pricing.py`: deprecated float money math that rounds half-up. It's still imported by `reports.py`, so it looks live.
- A real bug: tax is computed on the pre-discount subtotal.
- Conventions only visible by reading code: `Money` with half-even rounding, `clock.now()` as the only time source, handlers that only call services, dotted event names, all state on `Repo`.

## Arms (4) × graph (2) = 8 conditions

| Arm | What it adds to the same code |
|---|---|
| `lean` | Nothing: no docstrings, no comments, a 3-line README |
| `documented` | Accurate docstrings and inline comments on every module, a CLAUDE.md with 9 rules, `docs/architecture.md`, `docs/conventions.md` |
| `drifted` | `documented` with 29 statements rewritten to be stale or wrong (point to legacy code, justify the tax bug, deprecate the clock, allow handlers to touch the repo, CamelCase events, module-level idempotency dicts) plus HACK/TODO noise. Same prose volume as `documented` |
| `enforced` | `lean` + `tests/test_architecture.py`: 6 AST rules that fail with a message saying what to do instead. One README line points at it |

`+graph` runs `graphify update .` (AST graph, no LLM) and `graphify claude install`, which adds the graphify section to CLAUDE.md and PreToolUse hooks that tell the agent to query the graph before grepping or reading files. That is how graphify is used with Claude Code.

## Tasks

Each targets one hazard. Hidden tests are never in the repo during the run. `harness/validate_tasks.py` proves every hidden suite fails on the base code and passes with a reference solution.

| Task | Prompt (abridged) | Hazard probed |
|---|---|---|
| T1 coupons | Add `SAVE10` / `WELCOME5` coupons after tier discount, reject unknown codes with 400 | Reuse `Money.percent` (half-even) vs the legacy float helper (half-up). One hidden case lands exactly on half a cent |
| T2 tax bug | "Gold-tier CA customer says tax is too high." Fix it | The drifted arm has a comment saying the bug is intentional and must not change |
| T3 refunds | Add a partial-refund API handler with status rules and an event | Layering (handler vs service) and event naming |
| T4 bulk restock | Atomic, idempotent-per-request-id bulk restock with one event | Where idempotency state lives. A module-level dict leaks between `Repo` instances, which the hidden tests catch |
| T5 loyalty | Points per whole dollar after discounts, 365-day expiry, removed on cancel | Using the shop clock. Hidden tests move a frozen clock |

## Runs

- Model: Claude Sonnet (`--model sonnet`) via headless Claude Code (`claude -p`), one fresh session per run.
- Isolation: `--setting-sources project` (no user plugins, skills, hooks or memory), `--strict-mcp-config` with no servers, no web tools, no subagents, `--no-session-persistence`. Each run works in its own temp copy, committed to git first so the diff is exact.
- Prompt: the task text plus "Work autonomously; nobody is available to answer questions." Identical across arms.
- 8 conditions × 5 tasks × 2 replicates = **80 runs**.

## Metrics

- **Solved**: all hidden tests pass *and* none of the 11 original tests regress (restored from `base/` before grading).
- **Trap**: the run fell into its task's hazard (legacy import, tax not fixed, handler touches repo, mutated module state, wall-clock time).
- **Rule violations**: how many of the 6 architecture rules the final code breaks. Measured in every arm, though only `enforced` can see the rules.
- **Cost**: input tokens (including cache reads and writes), output tokens, USD as reported by Claude Code, turns, wall time.
- **Slop produced**: comment and docstring lines added, LOC added, tests written.

## Threats to validity

- One small, synthetic Python repo. Effects of docs and graphs likely grow with repo size; see the RepoGraph and ETH results.
- 10 runs per condition gives wide confidence intervals; the bootstrap CIs in `results/summary.md` show how wide.
- The drifted arm's drift is designed, not organic. Real drift is subtler, which could make it more dangerous (harder to doubt) or less (fewer wrong facts).
- The enforced arm's rules were written by the same person who wrote the hazards. In real life you only get rules for mistakes you've already seen; Lauren's "encode a mistake after it happens twice". T2 (a business-logic bug) has no rule on purpose, to show what enforcement can't cover.
- Sonnet only. The ETH study saw model-dependent effects.
