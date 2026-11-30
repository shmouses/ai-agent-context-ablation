# Social post drafts

## LinkedIn

Does documenting your codebase make coding agents better?

I tested it. Same 570-line codebase in four versions, 80 Claude Code sessions, hidden tests:

• No comments at all: 100% of tasks solved
• Accurate comments, docstrings and a CLAUDE.md: 100% solved, 39% more cost per task
• The same docs, partly out of date: 60% solved
• No prose, conventions written as failing tests: 100% solved, 17% more cost

The interesting part is *which* stale docs did damage. A comment saying a tax bug was "intentional, do not change" was ignored every time: the task contradicted it. But stale advice on how to build new things ("keep request ids in a module-level dict", "use datetime.now directly") was followed into bugs again and again.

A code knowledge graph (graphify) added tokens and changed nothing on a repo this size.

It's a test of Lauren Tan's argument in "All Code Is Slop (Except Mine)": invest in architecture, lint and tests before prose. On this evidence she's right, with one refinement: the danger is stale guidance, and that's what a CLAUDE.md is.

Write-up, with the caveats: https://shmouses.github.io/writing/stale-docs-coding-agents/
Code, tasks and all 80 session logs: https://github.com/shmouses/ai-agent-context-ablation

## X (thread)

1/ Do docs make coding agents better? I ran 80 Claude Code sessions on 4 versions of one codebase.

No prose: 100% solved
Accurate docs: 100%, +39% cost
Stale docs: 60%
Rules as tests: 100%, +17% cost

2/ Agents ignored a stale "do not change this bug" comment every time; the task contradicted it. They followed stale *how-to* advice straight into bugs. The danger is stale guidance, which is what a CLAUDE.md is.

3/ A code knowledge graph added tokens and changed no outcomes on a small repo. Write-up: https://shmouses.github.io/writing/stale-docs-coding-agents/ Data: https://github.com/shmouses/ai-agent-context-ablation
