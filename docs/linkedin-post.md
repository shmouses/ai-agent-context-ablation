<!-- Schedule: Tuesday 1 December 2026, morning (e.g. 8:30 am Toronto time). Paste everything below the line. -->

---

I gave coding agents wrong documentation on purpose. They trusted it over the code in front of them.

Most advice on working with coding agents says: write a good CLAUDE.md, document your conventions, comment the tricky parts. Lauren Tan (Cursor, author of pstack) argues the opposite in "All Code Is Slop (Except Mine)": invest in architecture, lint and tests first, because prose rots.

So I tested it. One small codebase, four versions, 80 Claude Code sessions, graded by hidden tests the agent never saw:

→ No docs at all: 100% solved, $0.19 per task
→ Accurate docs and a CLAUDE.md: 100% solved, 39% more cost
→ The same docs, partly out of date: 60% solved
→ No docs, conventions written as failing tests: 100% solved, 17% more cost

The stale-docs drop isn't noise (p = 0.002 vs no docs), and in 38 of 40 test cells both repeat runs gave the same outcome.

The session logs were more interesting than the scores:

1. Docs beat code. In the stale version, agents opened the real clock module, saw it working, and in 3 of 4 runs still used the system clock, because the stale CLAUDE.md said to.

2. Agents follow advice, not contradictions. A comment saying a tax bug was "intentional, do not change" was ignored every time, because the task contradicted it. Stale how-to advice was followed straight into bugs.

3. The agent's own tests share its mistakes. All 8 failing runs wrote tests, the tests passed, and the agent reported success. Only independent tests caught the bugs.

4. Drift survives repair. Of the four agents that fixed the tax bug, three left the stale rule in CLAUDE.md for the next agent.

5. A code knowledge graph (graphify) added 9–36% to cost and changed no outcomes on a repo this small. That's consistent with the research, which shows graphs helping agents find code in large repositories.

What I'm taking from it:
• Missing docs cost nothing. Stale docs cost 40 points of success rate. If nobody will maintain a doc, delete it.
• Write conventions as checks, not paragraphs. Same result as good docs for less than half the extra cost, and a check can't silently go out of date.
• Don't let the agent grade itself.

Caveats: one small Python codebase, one model, two runs per cell. Three versions hit 100%, so the tasks were too easy to separate them.

Write-up with charts: https://shmouses.github.io/writing/stale-docs-coding-agents/
Code, tasks, all 80 session logs and the full analysis: https://github.com/shmouses/ai-agent-context-ablation

What's in your CLAUDE.md that nobody has checked in six months?

#AIEngineering #CodingAgents #ClaudeCode #DeveloperTools #LLM
