Getting an AI agent to talk is easy. Building one from a written brief in an hour, and proving it follows the rules, is the real skill. I built an open-source coach with Claude Code that teaches it, one step at a time.

The coach teaches one fixed method:
0. Set the stage
1. Understand the brief
2. Spec (every rule marked code or prompt)
3. Build small: tools tested without the model, then the agent
4. Prove it: a simulated user, graded in code, one pass/fail table
5. Fix one
6. Close

Gates: spec by minute 15, first live call by 35, first pass/fail table by 50.

It works one step at a time, reads your build before it comments, and asks before it tells. A drill mode runs the full hour with no hints and scores you at the end. A case generator makes new briefs from your requirements, or at random, so you are not just memorising four cases.

It runs as a Claude Code plugin ("coach me") or as a local web UI on your own Anthropic API key.

Bundled cases are fictional; nothing here refers to any real company's process. It is MIT licensed.

One rule I would pass on: code only if the model can't skip it.

Full write-up on Medium: https://medium.com/@saiki.andey/learning-to-build-an-ai-agent-live-with-an-ai-coach-440a5d604a68
Repo: https://github.com/andey0Saikiran/agent-build-coach
Docs: https://andey0saikiran.github.io/agent-build-coach/

#AIAgents #ClaudeCode #LLM #OpenSource #AIEngineering
