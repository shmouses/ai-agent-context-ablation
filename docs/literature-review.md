# Literature review: does repo prose help or hurt coding agents?

Compiled 29 November 2026. Each claim is tied to its source. Where I only saw a secondary summary, I say so.

## 1. Repository context files (AGENTS.md / CLAUDE.md)

**Gloaguen et al., "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?" (ETH Zurich, arXiv 2602.11988, Feb 2026).** This is the most direct prior work.
- Tested Claude Code + Sonnet 4.5, Codex + GPT-5.2 / GPT-5.1 Mini, and Qwen Code + Qwen3-30B-Coder.
- Context files did not generally raise task success and raised inference cost by more than 20% on average.
- LLM-generated (`/init`-style) files lowered success by about 3%. Developer-written files raised it by about 4%, but on their own CTXbench the +2.4 point gain was not significant (p = .21).
- Mechanism: generated files mostly restate what the repo already says. With the repo's other docs removed, the generated files became helpful (+2.7%).
- Agents do follow the instructions, and context files make them explore and test more. That is where the extra cost goes.
- Sources: [arXiv abstract](https://arxiv.org/abs/2602.11988), [HTML v3](https://arxiv.org/html/2602.11988v3), [ETH SRI page](https://www.sri.inf.ethz.ch/publications/gloaguen2026agentsmd), [DAIR summary](https://academy.dair.ai/blog/agents-md-evaluation).

**"Agent READMEs: An Empirical Study of Context Files for Agentic Coding" (arXiv 2511.12884).** A descriptive study of what real context files contain. It doesn't measure task outcomes. [PDF](https://arxiv.org/pdf/2511.12884).

*Caution:* one blog post claims AGENTS.md raised Claude's SWE-bench Verified resolve rate from 54.3% to 61.3% and attributes this to Anthropic. I could not find a primary source, so I don't rely on it. [seanlewis08.github.io](https://seanlewis08.github.io/posts/evaluating-agents-md/).

## 2. Wrong, stale or adversarial comments

- **"When Comments Mislead: An Empirical Study of Outdated Comments in LLM-Based Code Completion" (2026).** Outdated comments pull completions toward the old implementation, giving plausible code that is wrong. [DOI](https://doi.org/10.1145/3832783.3834359).
- **"How Accurately Do Large Language Models Understand Code?" (arXiv 2504.04372).** Misleading comments cut accuracy more than misleading variable names (24.55% vs 28.7% average accuracy in their setup). Models lean on comments for meaning. [HTML](https://arxiv.org/html/2504.04372v1/).
- **CodeCrash (arXiv 2504.14119).** Even when told to ignore comments, models lose pass@1 because they treat misleading comments as authoritative. [PDF](https://arxiv.org/pdf/2504.14119v3).
- **"Inside Out: How Comment Internalization Steers LLMs for Better or Worse" (arXiv 2512.16790).** Comments steer models in both directions. [PDF](https://arxiv.org/pdf/2512.16790).
- **Counterpoint, "LLM Code Reviewers Are Harder to Fool Than You Think" (arXiv 2602.16741).** In *review* (finding vulnerabilities), adversarial comments had no significant aggregate effect. The comment effect looks strongest in *generation*. [HTML](https://arxiv.org/html/2602.16741).
- Search summaries also mention an older test-generation study: incorrect comments hurt a lot, while missing comments barely mattered. I didn't open it, so treat this as a lead to follow up.

## 3. Irrelevant context in general

- **Chroma, "Context Rot" (July 2025).** Across 18 models, reliability falls as input grows, and topically similar distractors hurt most. Claude models did markedly better in the focused condition. [Report](https://trychroma.com/research/context-rot), [replication code](https://github.com/chroma-core/context-rot).

## 4. Repository knowledge graphs

- **RepoGraph (ICLR 2025, arXiv 2410.14684).** A line-level repository graph as a plug-in. It reported an average 32.8% relative improvement in SWE-bench success across agent and procedural frameworks. [arXiv](https://arxiv.org/abs/2410.14684).
- **CodexGraph (arXiv 2408.03910).** Agents query a static-analysis graph database. Evaluated on CrossCodeEval, SWE-bench and EvoCodeBench. [HTML](https://arxiv.org/html/2408.03910v2).
- **graphify.** Its headline "71.5x fewer tokens" comes from one self-reported 52-file corpus. The code benchmark is six questions on one repo, and reviewers note no independent audit. On small corpora the graph adds structure more than compression. [Benchmark analysis](https://pantheon-org.github.io/agentic-context/analysis/graphify/), [critique](https://blog.gopenai.com/the-71-5x-token-cut-is-measured-on-52-files-the-code-benchmark-is-six-questions-32fc44807837).

- **2026 graph-retrieval work reports localization gains, not necessarily end-to-end or cost gains.** [RPG-Encoder (arXiv 2602.02084)](https://arxiv.org/abs/2602.02084) reports function-level localization on SWE-bench Verified (93.7% Acc@5). [LARGER (arXiv 2605.16352)](https://arxiv.org/abs/2605.16352) compares graph retrieval with BM25, Agentless, SWE-agent, OpenHands, Claude Code and LocAgent, and reports time, tokens and cost; its graph index is built once per repository. I read only the abstracts and search summaries.
- **Cautions.** [Engineering Reliable Coding Agents (arXiv 2608.13867)](https://arxiv.org/abs/2608.13867) notes that serializing a graph to text can erase structure, and that retrieval gains get misattributed when localization, context construction and patch generation aren't evaluated separately. [TokenEconomizer (arXiv 2610.22732)](https://arxiv.org/abs/2610.22732) treats structural context tools (Aider's repo map, Serena) as fixed strategies to compare on cost, not as guaranteed savings. (Abstracts and summaries only.)
- **How this experiment fits.** All of the graph evidence above is about *finding* code in large repositories. This experiment's repo is 13 modules and 570 lines, so there was nothing to find, and every failure came from wrong instructions, which a code graph doesn't contain. The no-effect result here is consistent with the literature, not a contradiction of it. See section 5 of [results/ANALYSIS.md](../results/ANALYSIS.md).

## 5. Deterministic checks as feedback

- **Blyth et al., "Static Analysis as a Feedback Loop" (arXiv 2508.14419).** Pylint/Bandit feedback loops improve quality and security beyond functional correctness. [arXiv](https://arxiv.org/abs/2508.14419v1).
- **Dolcetti et al., "Helping LLMs Improve Code Generation Using Feedback from Testing and Static Analysis" (arXiv 2412.14841).** With test and static-analysis feedback, the best model fully repaired 62% of incorrect files and fixed 89% of vulnerabilities. [arXiv](https://arxiv.org/pdf/2412.14841).

## 6. Smells and debt in agent code

- **CodeSmellEval (arXiv 2412.18989)** measures how likely a model is to emit specific smells. **"AI-Generated Smells" (arXiv 2605.02741)** reports a distinct "machine signature" of technical debt in agent-written code. Neither directly tests whether agents *copy* smells already present in the repo. That gap is what the `legacy_pricing.py` trap in this experiment probes.

## What the literature predicts for this experiment

| Hypothesis | Prior evidence |
|---|---|
| Accurate docs give a small or no gain at a higher token cost | ETH AGENTS.md study |
| Stale docs and comments actively hurt | Outdated-comment, CodeCrash and comprehension studies |
| Enforced checks beat prose | Static-analysis feedback studies; Lauren Tan's talk (practitioner claim, not a controlled study) |
| A code graph helps navigation more in large repos than small ones | RepoGraph (large SWE-bench repos); graphify's own caveat on small corpora |

The gap: no study I found compares accurate prose, stale prose and *enforced* rules on the same code with the same tasks. That comparison is what this repo runs.
