---
layout: page
title: FAQ
---

# FAQ

**Do I need an API key for Claude Code mode?** The coach itself runs on your Claude Code plan. The agent you build and its evals call the API, so yes, a key in your build folder's `.env`.

**Is this tied to a real company's process?** No. It teaches a method for a timed live-build format. It makes no claim about any company's process.

**Why does the coach not just show the answer?** Because you will not have it in the room. It asks first, then tells.

**Why code checks instead of asking a model to grade?** Code is repeatable and cheap, and it cannot be talked into a pass. Use a model judge only for what code cannot see, and say so.

**Can I use another language or channel?** Yes. Bring your own brief or generate a case with `--channel chat`.

**Can I use it for a team workshop?** Yes, each learner needs their own key or plan.

**Does it send my code anywhere?** The web UI sends the files the coach reads to the Anthropic API as part of the conversation, after masking key-like strings. Nothing else leaves your machine.
