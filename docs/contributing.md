---
layout: page
title: Contributing
---

# Contributing

- The method is fixed (six steps, three gates). Propose changes as issues first.
- Method text lives in `plugin/skills/coach/method/`; `beats.yaml` and the step files must stay in step.
- Cases are fictional: no real company, person or employer, no personal data, no absolute home paths.
- Never read, print or commit a `.env` file.
- Tests use fakes and never call the API: `python3 -m pytest -q`.
- Python 3.10 or newer, only the packages in `pyproject.toml`.
- Models in code: coach and agent `claude-opus-5-5`, simulated user `claude-haiku-5-5`, judge `claude-sonnet-5-5`. Never pass `temperature` or `tool_choice`.

Interfaces between modules are in `CONTRACTS.md` in the repo root.
