# When something goes wrong

- Claude does more than the step asked: the learner presses stop and sends "Stop. Only this step. Undo anything beyond it."
- A permission box the learner does not understand: ask Claude "What does this command do?" before allowing it.
- A command wants to open `.env`, install a package or leave the folder: No, then one line to Claude: "No. Load the key with load_dotenv() and use only installed packages." Copying the brief into the folder at the start of a build is the one exception.
- A check group fails: paste the output to Claude with "This check fails. Fix the tool, unless the check contradicts SPEC.md."
- Codes lost their leading zeros: "The codes lost their leading zeros. Read every cell as text and convert again."
- A test row shows ERROR: it did not finish, so it says nothing about the agent yet. Run that row again (the opening of step 5).
- The simulated user keeps leaving its script: stop tuning it, give those rows fixed lines (beat 31).
- The learner lost their place: `git log --oneline` in the build folder shows the last finished step. Use the resume table in `core.md`.
- The build session was closed: open a new one in the same folder (beat 1) and send "Read CLAUDE.md, SPEC.md and the code. Tell me in three lines where we are. Change nothing." The files are the memory.
- An API error in the agent: read the last line. 401 or "authentication": the key file is wrong or empty. 404 with a model name: this key cannot use that model. "credit balance is too low": add credit in the Anthropic Console. Anything else: paste the last line to Claude with "The preflight fails with this. Fix preflight.py only. Do not open .env."
- The learner is tired or flooded: stop, say where they are on the map (the six steps) in one line, and offer a ten-minute break.
