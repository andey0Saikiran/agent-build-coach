---
layout: page
title: Quickstart
---

# Quickstart

## Prerequisites

- Python 3.10 or newer (`python3 --version`)
- git
- Claude Code, signed in (`claude --version`)
- An Anthropic API key with access to `claude-opus-5-5`, `claude-sonnet-5-5` and `claude-haiku-5-5`. The agent you build and its evals call the API, so you need the key in every option.

## Option A: Claude Code from a clone

```bash
git clone https://github.com/andey0Saikiran/agent-build-coach
cd agent-build-coach
claude
```

In the session, type:

```text
coach me
```

The coach lists the bundled cases, asks for a mode, and starts at step 0. Pick `guided` for a first run.

## Option B: install the plugin anywhere

```bash
claude plugin marketplace add andey0Saikiran/agent-build-coach
claude plugin install agent-coach@agent-build-coach
```

Then, in any Claude Code session:

```text
/agent-coach:coach
```

Without a clone the bundled cases are not available (they live outside the plugin). You can bring your own brief or generate a case with `/agent-coach:new-case`. For the bundled cases use Option A.

## Option C: web UI on your own key

```bash
git clone https://github.com/andey0Saikiran/agent-build-coach
cd agent-build-coach
pip install -e .
cp .env.example .env
```

Open `.env` in an editor and put your key after `ANTHROPIC_API_KEY=`. Or skip the file and export it:

```bash
export ANTHROPIC_API_KEY="your-key-here"
```

Start it:

```bash
agent-coach web
```

Open <http://127.0.0.1:8765>. Flags: `--host`, `--port`, `--no-open`.

## Generate a case

```bash
agent-coach new-case --from-requirements my-requirements.md --slug pharmacy-refills
agent-coach new-case --random --difficulty medium --channel chat
agent-coach cases
```

`--from-requirements -` reads stdin. Both generators need the key. See [generator](generator.md).

## Your first session, step by step

1. Choose a case and **Learn step by step** (`guided` mode).
2. The coach asks you to make an empty build folder outside the repo, for example `mkdir ~/my-build && cd ~/my-build && git init`, and to open a second Claude Code session there. That second session is the one that builds. The coach session only coaches.
3. Follow one message at a time. Type `done` when the build session has stopped.
4. Stuck? Press **I'm stuck** in the web UI, or type it in Claude Code. When you are ready for the clock, start over with **Practise against the clock** (`paced`), then **Mock interview** (`drill`).

## Build folder layout

```text
my-build/
  CLAUDE.md  problem.md  SPEC.md
  tools.py   agent.py    evals.py
  .env       .gitignore
```

`.gitignore` must contain `.env` and `__pycache__/`.

## Cost notes

- The Claude Code plugin uses your Claude Code plan. The API is used by what you build: the agent (Opus), the simulated user (Haiku), the judge (Sonnet).
- The web UI also bills every coach message to your key.
- Start with the small proof (three to six conversations). Check current prices and set a spend limit in the Anthropic console.

## Windows notes

- Use PowerShell or WSL. `Copy-Item .env.example .env` replaces `cp`. Set the key with `$env:ANTHROPIC_API_KEY = "..."`.
- If `agent-coach` is not on `PATH`, run `python -m coachlib.cli web`.
- Use `py -3` where the docs say `python3`.

## Safety notes

- The key is read from the environment or `.env` in code. It never goes to the browser, a log or a file the coach writes.
- The coach never opens `.env`. The folder reader is read-only, refuses `.env*`, outside paths and binary files, caps file size, and masks key-like strings.
- The web UI listens on `127.0.0.1` only by default and has no login. Keep it local.
- Never commit `.env`.

Next: [the method](method.md).
