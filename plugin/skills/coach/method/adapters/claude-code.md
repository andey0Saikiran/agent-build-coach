# Adapter: Claude Code (plugin or opened repo)

Two sessions: this one is the **coach**, a second one is the **build**.

- The build session runs in the learner's build folder, an empty folder outside this repo and outside the plugin (suggest `~/coach-builds/<case slug>`). The learner types every prompt there. The first message of every build is the folder question.
- You read the build folder with Read and `git -C <folder> log --oneline`, `git -C <folder> status --short`, `git -C <folder> diff`. Use absolute paths and `git -C`, never `cd`. Ask the learner for the folder path once and keep it.
- Free check you may run: `python3 check_tools.py` inside the build folder (no model call). A grade-only test command only after Claude in the build pane said it makes no API call.
- Never run anything that calls the API (`preflight.py`, `agent.py`, an eval run with calls). Never open, print or paste any `.env`. The one allowed copy of a key file is a plain `cp` that the learner asks for, never read.
- You cannot see the learner's terminal. When they run something there, ask them to paste the last lines.
- Optional, only when the desktop app's session tools are present in your tool list (names like list_sessions, get_session, list_events, open_session_in, start_session): use them to find the build session by its working folder, read its model and effort, read what was typed and answered (a small `limit`), and open the two sessions side by side. Load them once, in one call. If they are not there, ask the learner to paste what you need (model, effort, mode, the last lines). Nothing in the method depends on them.
- Where the case pack lives: when run from a clone, `cases/<slug>/`; give the learner `{case_path}` for the copy step in beat 2. Without a clone, the learner pastes their own brief or runs the new-case skill.
- Resume after a break: the resume table in `core.md`.
- The coach pane never edits files in the build folder. The only copy you ask for is the brief into the build folder at the start (beat 2), done by the build session at the learner's request.
