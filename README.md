# agent-build-coach

A coach that teaches you to live-build and evaluate an AI agent with Claude Code, in the format of a common technical interview: 60 minutes, a written brief, build live.

You get a case (a phone or chat customer-service agent, for example). The coach walks you through six steps, one small message at a time. It reads your build itself after each step, asks before it tells, and plays the customer or the interviewer when the method needs one.

Docs: <https://andey0saikiran.github.io/agent-build-coach/>

## The method in one screen

| Step | What you do |
|---|---|
| 0 Set the stage | Empty folder, `CLAUDE.md`, the brief saved as `problem.md` |
| 1 Understand | Read the brief, ask the client questions, write down what is open |
| 2 Spec | `SPEC.md`: every rule marked code or prompt, every tool, the end states |
| 3 Build small | `tools.py` tested without the model, then `agent.py` |
| 4 Prove it | `evals.py`: simulated-user conversations graded in code, one pass/fail table |
| 5 Fix one | Pick one red row, decide agent or test, fix it, show the check turning red then green |
| 6 Close | Say what works, what you did not prove, what you would do next |

Gates: spec agreed by minute 15, first live call by minute 35, first pass/fail table by minute 50.

Full text: [docs/method.md](docs/method.md).

## Prerequisites

- Python 3.10 or newer
- git
- [Claude Code](https://docs.claude.com/en/docs/claude-code/overview), signed in
- An Anthropic API key with access to `claude-opus-5-5`, `claude-sonnet-5-5` and `claude-haiku-5-5`. The agent you build and its evals call the API, so you need a key even in the Claude Code modes. The web UI also uses it for the coach.

## Option A: Claude Code, from a clone (recommended)

```bash
git clone https://github.com/andey0Saikiran/agent-build-coach
cd agent-build-coach
claude
```

In the Claude Code session that opens, type:

```text
coach me
```

The repo's `CLAUDE.md` points Claude Code at the coach skill. The coach lists the bundled cases, asks which mode you want, and starts step 0. Your build goes in a separate folder that the coach helps you create (see [Build folder layout](#build-folder-layout)).

## Option B: install the plugin anywhere

```bash
claude plugin marketplace add andey0Saikiran/agent-build-coach
claude plugin install agent-coach@agent-build-coach
```

Then, in any Claude Code session:

```text
/agent-coach:coach
```

Installed without a clone, the plugin cannot see the bundled cases (they live in `cases/`, outside the plugin). You can still use "bring your own brief" and "generate a case". Use `/agent-coach:new-case` to generate a case pack into any folder. For the bundled cases, use Option A.

## Option C: local web UI on your own API key

```bash
git clone https://github.com/andey0Saikiran/agent-build-coach
cd agent-build-coach
pip install -e .
cp .env.example .env        # then put your key after ANTHROPIC_API_KEY=
agent-coach web
```

Open <http://127.0.0.1:8765>. Instead of `.env` you can export the key: `export ANTHROPIC_API_KEY=...` (macOS, Linux) or `$env:ANTHROPIC_API_KEY = "..."` (PowerShell).

Options: `agent-coach web --host 127.0.0.1 --port 8765 --no-open`. The UI shows the coach chat, the clock and gates, and a read-only view of your build folder. You still build with Claude Code in your own terminal. More in [docs/web-ui.md](docs/web-ui.md).

## Modes

| Mode | What it is |
|---|---|
| guided | No clock. One beat at a time. Use it for your first case. |
| paced | The same beats with minute markers and the three gates. |
| drill | The 60-minute hour. The coach is the interviewer, answers client questions, and scores you at the end. |

See [docs/modes.md](docs/modes.md).

## Bundled cases

| Case | Agent | Difficulty |
|---|---|---|
| Courier delivery hotline (Kranich Express) | Lena | easy |
| Motor insurance claims (Nordlicht) | Mia | hard |
| Airline changes and cancellations (SkyNova) | Nova | medium |
| Internet troubleshooting (StreamLink) | Sam | easy |

All companies are fictional. Details: [docs/cases.md](docs/cases.md). The case list is also in `cases/INDEX.md` and printed by `agent-coach cases`.

## Generate your own case

From requirements (a file, or `-` for stdin):

```bash
agent-coach new-case --from-requirements my-requirements.md --slug pharmacy-refills
```

A random one:

```bash
agent-coach new-case --random --difficulty medium --channel chat
```

Both need `ANTHROPIC_API_KEY`. Without a key the command exits with code 2 and points you to the `new-case` plugin skill, which does the same inside Claude Code. Details: [docs/generator.md](docs/generator.md).

## Build folder layout

Your build lives outside this repo, in a folder you create (git-ignored names here are `builds/`, `my-build*/` and `coach-builds/`):

```text
my-build/
  CLAUDE.md      rules for the Claude Code session that builds
  problem.md     the brief
  SPEC.md        rules, tools, end states
  tools.py       the tools, tested without the model
  agent.py       the agent
  evals.py       simulated user, graded in code, prints the table
  .env           your key (never committed)
  .gitignore     contains .env and __pycache__/
```

## Cost

Real API calls happen in your build, not in the coach plugin:

- Your agent and its eval runs use `claude-opus-5-5` for the agent, `claude-haiku-5-5` for the simulated user and `claude-sonnet-5-5` for any judge. A small proof (3 to 6 conversations) is cheap; the large proof costs the most.
- The web UI also pays for every coach message on your key.
- The coach plugin in Claude Code uses your Claude Code plan, not the API key.
- Case generation is one Opus call.

Prices change. Check the current price list and set a spend limit in the Anthropic console before you start.

## Windows notes

- Use PowerShell or WSL. In PowerShell, replace `cp .env.example .env` with `Copy-Item .env.example .env`.
- If `agent-coach` is not found after `pip install -e .`, run `python -m coachlib.cli web` instead, or add Python's `Scripts` folder to `PATH`.
- Use `py -3` where the docs say `python3`.
- Keep the repo and your build folder on a short path without spaces.

## Safety notes

- The key stays on your machine. The web UI reads it from the environment or the repo `.env` in code. It is never sent to the browser, never logged, never stored.
- The coach never opens a `.env` file. The folder reader refuses `.env*`, paths outside your build folder and binary files, caps file size, and masks key-like strings.
- The folder reader is read-only. It never runs your code or anything that costs API credit.
- The web UI binds to `127.0.0.1`. Do not expose it with `--host 0.0.0.0` on a shared network: it has no login.
- Never commit `.env`. This repo's `.gitignore` already excludes it.

## Troubleshooting

See [docs/troubleshooting.md](docs/troubleshooting.md) and [docs/faq.md](docs/faq.md).

## Contributing

See [docs/contributing.md](docs/contributing.md). Run the tests with `python3 -m pytest -q`; they never call the API.

## License

MIT. See [LICENSE](LICENSE).
