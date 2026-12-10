---
layout: page
title: Claude Code
---

# Claude Code

## From a clone

```bash
git clone https://github.com/andey0Saikiran/agent-build-coach
cd agent-build-coach
claude
```

Say `coach me`. The repo's `CLAUDE.md` sends Claude to the coach skill. The bundled cases are available.

## As a plugin

```bash
claude plugin marketplace add andey0Saikiran/agent-build-coach
claude plugin install agent-coach@agent-build-coach
```

Then `/agent-coach:coach`, or `/agent-coach:new-case` for a case. Plugin files are copied to a cache, so the skills only see files inside the plugin. The bundled cases are outside it, so use a clone for those.

## Two sessions

Run two Claude Code sessions:

1. The coach session, in the clone (or anywhere with the plugin).
2. The build session, in your empty build folder. The coach writes the prompts for it; you paste them.

The coach reads your build folder (read-only, with `git -C`). It never writes into it, never opens `.env`, and never runs anything that calls the API.

## Settings that help

Use the Opus model for the build session, Accept edits mode, and a medium or high effort. Ask `Which folder are we in? Reply with the path only.` first: building in the wrong folder is the most common slip.
