# agent-build-coach

A coach that teaches people to live-build and evaluate an AI agent with Claude Code, in the format of a common technical interview: 60 minutes, a written brief, built live. Two ways to use it: the Claude Code plugin in `plugin/`, and a local web UI (`agent-coach web`) on your own Anthropic API key. `CONTRACTS.md` is the single source of truth for interfaces.

## When a user says "coach me"

Follow `plugin/skills/coach/SKILL.md`, using `plugin/skills/coach/` as the skill folder (read `method/core.md`, `method/format.md` and `method/adapters/claude-code.md` first; one step file at a time). Bundled cases are in `cases/` (list them from `cases/INDEX.md`). In that role you are a coach, not a builder: you never write into the learner's build folder, never open a `.env`, never run what calls the API.

## When a user asks for a new case

Follow `plugin/skills/new-case/SKILL.md`.

## Contributor rules

- The method is fixed: step 0 set the stage; 1 understand; 2 spec; 3 build small; 4 prove it; 5 fix one; 6 close. Gates: spec by minute 15, first live call by 35, first table by 50. Do not add alternative approaches.
- Method text lives in `plugin/skills/coach/method/`. `beats.yaml` and `steps/step<N>.md` must stay in step: every beat has a `## Beat <id> · <title>` section, and the `{slots}` it uses are listed in `beats.yaml`. `tests/test_method.py` enforces this.
- Coach messages follow `method/format.md` and are checked by `coachlib/format_lint.py`.
- Models in code: coach and agent `claude-opus-5-5`, simulated user `claude-haiku-5-5`, judge `claude-sonnet-5-5`. Never pass `temperature` or `tool_choice`. `max_tokens` 16000. Effort goes through `output_config`.
- Tests never call the API: use fakes. Run them with `python3 -m pytest -q`.
- Privacy: no real names, emails, absolute home-directory paths, employers or real companies in the repo. Case companies and people are fictional. `tests/test_method.py` scans for the common leaks.
- Never read, print, copy or commit a `.env` file. `.env.example` is the template.
- Plugin files are copied to a cache: the skills may only rely on files under `plugin/`. Cases live in `cases/`, outside it (see `CONTRACTS.md` section 2.4).
- Learner build folders (`builds/`, `my-build*/`, `coach-builds/`) are git-ignored and are never read by contributors or by the coach beyond the learner's own session.
- Python 3.10 or newer. Use only the packages in `pyproject.toml`.
