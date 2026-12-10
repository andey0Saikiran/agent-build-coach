---
layout: page
title: Troubleshooting
---

# Troubleshooting

| Problem | Fix |
|---|---|
| `agent-coach: command not found` | Run `pip install -e .` in the clone, or `python3 -m coachlib.cli web`. On Windows add Python's `Scripts` folder to `PATH`. |
| `new-case` exits with code 2 | No API key found. Set `ANTHROPIC_API_KEY` or use `/agent-coach:new-case`. |
| 401 or authentication error | The key is wrong, empty, or has trailing spaces in `.env`. |
| 404 or "model not found" | Your key lacks access to a model. Check the model names in the [quickstart](quickstart.md). |
| Port 8765 is busy | `agent-coach web --port 8766`. |
| Plugin cannot find cases | Plugin installs see no bundled cases. Use a clone, or generate a case. |
| Claude Code bills the API instead of your plan | `ANTHROPIC_API_KEY` is exported in your shell profile. Keep the key in the build folder's `.env` only. |
| The build is in the wrong folder | Ask the build session for its folder path first, and fix it before any file is written. |
| The coach says it cannot read a file | The reader refuses `.env*`, binary files, files outside the build folder, and very large files. Paste the relevant lines instead. |
| A check passes but the agent looks wrong | The check grades end states only. Add a scenario for the behavior, and look at what the check does not cover. |
| The table differs on each run | The simulated user varies. Fix its lines in the scenario, and run each scenario more than once. |
