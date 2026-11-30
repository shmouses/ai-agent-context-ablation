Do docs make coding agents better? I tested it. Stale docs made them worse.

Most advice on working with coding agents says: write a good CLAUDE.md, document your conventions, comment the tricky parts.

Lauren Tan (Cursor, author of pstack) argues the opposite in "All Code Is Slop (Except Mine)": invest in architecture, lint and tests first, because prose rots into slop that agents copy.

So I built one small codebase in four versions and ran 80 Claude Code sessions against it, graded by hidden tests the agent never saw:

→ No comments or docs: 100% of tasks solved, $0.19 per task
→ Accurate docs and a CLAUDE.md: 100% solved, 39% more cost
→ The same docs, partly out of date: 60% solved
→ No docs, conventions written as failing tests: 100% solved, 17% more cost

The most useful finding was which stale docs did the damage.

A comment said a tax bug was "intentional, do not change." All four agents ignored it and fixed the bug, because the task contradicted it.

But stale how-to advice, like "keep request ids in a module-level dict" or "use the system clock directly," was followed straight into bugs. Nothing in the task gave the agent a reason to doubt it.

Three takeaways for anyone building agent harnesses:

1. Missing docs cost nothing here. Stale docs cost 40 points of success rate. If nobody will maintain a doc, delete it.
2. Accurate docs bought no accuracy on code the agent could already read. They have to earn a ~40% token premium.
3. Write conventions as checks, not paragraphs. A failing test with a clear message gave the same result for less, and it can't silently go out of date.

I also added a code knowledge graph (graphify) to every version. It added tokens and changed no outcomes on a repo this size.

The caveats matter: one small Python codebase, one model, two runs per cell. Three versions hit 100%, so the tasks were too easy to separate them. The stale-docs effect is the one that clears the noise.

Write-up: https://shmouses.github.io/writing/stale-docs-coding-agents/
Code, tasks and all 80 session logs: https://github.com/shmouses/ai-agent-context-ablation

What's in your CLAUDE.md that nobody has checked in six months?

#AIEngineering #CodingAgents #ClaudeCode #DeveloperTools #LLM
