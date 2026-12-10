---
layout: page
title: Web UI
---

# Web UI

The same coach as the plugin, in a local page, on your own Anthropic API key.

```bash
pip install -e .
cp .env.example .env     # put your key after ANTHROPIC_API_KEY=
agent-coach web          # http://127.0.0.1:8765
```

Flags: `--host 127.0.0.1`, `--port 8765`, `--no-open` (do not open a browser tab).

## What you see

**The start page** asks three questions in order:

1. **Choose a practice problem.** Cards show each bundled case with its difficulty, channel and agent. "Make a new practice problem" writes one from your description, or at random ("Surprise me"), and shows a plain preview before you add it.
2. **Choose how to practise.** Learn step by step (no clock), Practise against the clock (60 minutes, checkpoints at 15, 35 and 50), or Mock interview (quiet interviewer, feedback at the end).
3. **Choose where you'll build.** An empty folder for Claude Code. The page gives you the `mkdir` command to copy. You can leave it empty and set it later.

**The coaching screen** has:

- A step bar with the seven steps and what each one means.
- The conversation. Every prompt to paste into Claude Code sits in a grey box with a **Copy** button.
- **Your next move**: the coach's last instruction, highlighted above the message box, with one-click replies (`done`, `next`, **I'm stuck**, **What do these words mean?**).
- **Your build folder**: the files Claude made and the saved git checkpoints. The coach reads this folder through read-only tools (list, read, `git log`, `git status`, `git diff`). It never runs or changes your code.
- **Your clock** (timed modes only), with the three checkpoints.
- **Help**: how to use the page, a glossary, and the seven steps. **Start over** returns to the start page; the old session stays saved on your computer.

You build in Claude Code in a second window. The web UI is the coach side only.

## Key handling

The key comes from the environment or the repo `.env`, loaded in code. It is never sent to the browser, never logged, never stored.

## Limits of the folder reader

Refuses `.env*`, paths outside the build folder and binary files. Caps file size. Masks anything that looks like a key. Read-only.

## Cost

Every coach message uses `claude-opus-5-5` on your key. Keep the session short and start a fresh one for each step block if cost matters.

## Local only

Default host is `127.0.0.1`. There is no login: do not bind to `0.0.0.0` on a shared network.
