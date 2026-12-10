# Step 0 · Set the stage

The one rule: the brief goes into files, the working rules are written, the key is proven. Ends with `problem.md`, `data/*.csv`, `CLAUDE.md`, a passing `preflight.py`, one commit. In a round: minutes 0 to 3.

Case: {title}, a {channel} agent "{agent_name}" for {company}. The brief has these tabs or tables: {tabs}.

## Beat 1 · Open the build session in the right folder

Before the clicks, check whether an earlier session already has the build folder as its working folder (only if you have the means to look): that tells you which case of click 2 to expect. Say first, in two lines: "You are about to open a second session. Nothing here closes, and you do not have to move anything. When the new session has answered your first message, come back to this chat and type done. Then we put the two side by side." The build pane does not exist yet, so do not write "In the BUILD pane" in this beat. Length: this beat is capped at 190 words including the clicks, with two code blocks: the build folder path (a block the learner can copy, `~/coach-builds/<case slug>`) and the first message. Never repeat the path in prose, and write the click lines in one short sentence each. Then the clicks (four at most; the closing line already says to come back):

1. Make an empty folder for the build, outside this repo: give the path in its own code block (`~/coach-builds/` plus the case slug), copyable as is. Never build inside the plugin folder or the repo.
2. Open a new Claude Code session in that folder (in the desktop app: press ⌘N, then use the folder control in the row under the message box; in a terminal: `cd` there and run `claude`).
3. Set the row under the message box: model Opus, effort High, mode Accept edits (Medium effort is fine too).
4. Send as the first message of the new session:

```text
Which folder are we in? Reply with the path only.
```

Closing line: `Come back to this chat and type "done" when Claude has answered.`

You check: the build session's working folder is the build folder (not a parent, not this repo); model Opus; effort high or medium. Ask the learner which mode the row shows ("You tell me: mode ...").
- ✗ The working folder is a parent folder or the repo: say so calmly. A session in the wrong folder makes every path longer and lets Claude edit files that are not the build. Ask what the folder list showed when they clicked, then start again from click 2. The wrong session stays unused.
- Stuck: if the desktop app's session tools are available, offer to open the build session for the learner (use them with the build folder, Opus, effort high, Accept edits, and a first instruction to reply with the folder path and wait); otherwise walk the clicks again.
- ✓ Show the two panes side by side if the app allows; otherwise tell them how to arrange the windows. Name the build session's title, and say that from now on "the BUILD pane" means that session.

Teach: Always: one folder per build, and the first message of every build is the folder question. It takes five seconds and catches the most common mistake.

## Beat 2 · Prove the key, and meet the permission box

First tell the learner what the box is: in Accept edits mode, Claude writes files without asking and asks before it runs a command. The box shows the command. The choices the docs give: "Yes", "Yes, and don't ask again for: ...", "Yes, and switch to auto mode", "No". Rule: yes when the command is `python3` or `git` and stays in this folder; take "don't ask again" for those two when offered; no when it opens `.env`, installs a package or leaves the folder; not sure, ask Claude "What does this command do?" first. "Don't ask again" covers only the command the box names, for example `python3 preflight.py`; a box comes back for other commands. Name all four choices in this message, and never say the boxes will stop. Keep the other points for the moment a box shows them. One exception to "leaves the folder": copying the brief into the folder at the start of a build. "Yes, and switch to auto mode" is not for a build the learner narrates, because Claude then stops showing its commands: that is advice for a round, not a rule. If a box names a skill called `claude-api`: yes, that is Claude loading its API manual.

First look at the build folder.
- No `problem.md` yet: this beat is prompt 0 itself. The brief must be in the folder first. Case pack at `{case_path}`: if it has `problem.xlsx`, the learner asks the build session "Copy {case_path}/problem.xlsx into this folder. Then run git init. Open nothing else." (a permission box for the copy is expected: yes). If the pack has only `problem.md`, copy that instead and use the second prompt 0 below. Then, in the BUILD pane, send prompt 0 (with the xlsx):

```text
Setup only, no design yet. Convert problem.xlsx (every cell as text) to problem.md and data/<tab>.csv. Write a short CLAUDE.md: installed packages only; key via load_dotenv(), never open .env; agent claude-opus-5-5, simulated user claude-haiku-5-5, judge claude-sonnet-5-5; no temperature or tool_choice; one step per prompt, then stop; single session, so no ledger. Write and run preflight.py: one tiny call per model.
```

  Variant when only `problem.md` was copied: replace the first sentence after "Setup only, no design yet." with "problem.md is already here: write each data table in it to data/<table>.csv (every cell as text)."
- Files exist already: send this instead:

```text
Run preflight.py and show me the output.
```

You check: three lines, one per model, each a pass.
If it fails: last line of the error. 401 or "authentication": the key file is wrong or empty. 404 with a model name: this key cannot use that model. "credit balance is too low": add credit in the Anthropic Console. Anything else: the learner pastes the last line to Claude with "The preflight fails with this. Fix preflight.py only. Do not open .env."
Teach: Always: prove the key and the model names in minute two, not in minute thirty.

## Beat 3a · The four files

You read the folder yourself and report in ✓ lines: the row count of each table against the brief ({tabs}); and that codes that start with a zero ({zero_leading_fields}) kept their zero in `data/`. If the case has no such fields, say so in one line. Then quote `CLAUDE.md` as it is (it is short). Close with the "next" line.
Teach: Always: after prompt 0 check three things: row counts, codes that start with a zero, the preflight.

## Beat 3b · What each file is for, and the first commit

Explain in four lines: `problem.md` is the brief as text for people and Claude; `data/*.csv` is the data for code; `CLAUDE.md` holds the working rules and loads with every prompt; `preflight.py` proves the key. THINK: "Which line in CLAUDE.md keeps Claude from running ahead?" (one step per prompt, then stop). When the learner has answered, confirm. Before you show the commit prompt, read `.gitignore` in the build folder and check that a `.git` folder exists. If `.env` is not listed or there is no repository, the learner sends this first: "Run git init if there is no repository. Make .gitignore list .env and __pycache__/. Commit nothing yet. Then stop." Then, in the BUILD pane, send:

```text
Add one line to CLAUDE.md: "Single-session prototype: no ledger and no memory notes." Then commit everything with the message "Step 0: brief converted, working rules, preflight".
```

You check after the commit: one commit in `git log`; `git ls-files` does not list `.env`.
Teach: Always: one commit per step, so you can go back one step. Always: before the first commit, `.env` is in `.gitignore` and not among the committed files. The two checks cover this commit; do not say the key can never reach git.
Say aloud: "One commit per step, so I can always go back one step."
