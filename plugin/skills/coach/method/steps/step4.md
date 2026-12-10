# Step 4 · Prove it

The one rule: show every scenario passing or failing; code checks first. In a round: minutes 35 to 50. Ends with `evals.py`, saved calls, a pass/fail table. Gate 3: first table by minute 50.

Time line, in the first message of beat 22: as in beat 15, the time now and how long the build has taken. Name no end time.

## Beat 22 · The test prompt

Explain a test for an agent first (`glossary.md`). Then say in two sentences how the new file differs from the one of step 3, because learners ask whether it exists already: `check_tools.py` tests the functions alone, without the model, and costs nothing; `evals.py`, which this prompt creates, runs the whole agent in real calls and costs API credit. In the BUILD pane, send:

```text
It works; now prove it. evals.py: the acceptance table as data with expected end states (what changed, not which tool ran); run each scenario against the real respond() with a simulated user on claude-haiku-5-5 that sticks to its script and ends once its goal is answered or refused; save the transcripts; then grade in code on the saved files: end state plus the never-break rules in the tool log; an API error is ERROR, not FAIL; print a pass/fail table and a count. What code can't check, list as unchecked. Run two scenarios first and stop.
```

Say aloud: "It talks. Now I prove it against the table we agreed, with checks in code."
Claude needs a few minutes. Do not wait for it. Closing line: `Say "next" as soon as you have sent it. Claude needs a few minutes, and we use them.` Then give beats 23 to 25 while Claude works. After the last call by hand, your reply to the learner's paste closes with: `Type "done" when Claude has stopped writing the tests.`

## Beat 23 · By hand: the first of three riskiest rows

Teach how to pick three rows for any brief: the rule whose break hurts most, the only place where data is written, the rule that depends most on the model's judgement. The case notes name them: {riskiest_rows} If none are given, pick them from the learner's acceptance table and say "my reading, not an answer key". The first row, usually a failed verification: in the BUILD pane's terminal, `python3 agent.py`, then the caller lines for it: {hand_calls}
The learner pastes the end. You check the end state the spec row names: for a failed verification, a {handover_name} after the second fail with one fixed closing sentence, and {agent_name} never says which part was wrong.

## Beat 24 · By hand: the second row

(optional) Same way, the second row from {riskiest_rows}: usually danger or an urgent rule. A new conversation. You check the end state the spec row names, for example a {handover_name} at once with the right reason and no lookup before it.

## Beat 25 · By hand: the third row

(optional) Same way, the third row from {riskiest_rows}: usually a "no" at the read-back before a change. You check, in the tool lines the learner pasted: a check call and no commit call. The paste does not show the data, so say "no commit call ran", not "nothing was written".
Say aloud: "While Claude writes the tests, I play the three riskiest rows by hand."

## Beat 26 · Two commands

When Claude has run two scenarios and stopped, in the BUILD pane, send:

```text
Give me two commands: one that runs every scenario, and one that only grades the saved files without calling the API. Also tell me which acceptance rows are not run as calls, and where they are checked. Change nothing.
```

You check: both commands are in the answer, and Claude says the grading command makes no API call. Note them. If Claude does not say so, do not run the grading command yourself in beat 27: the learner runs it and pastes the output. Rows run as calls plus rows checked elsewhere must add up to the rows agreed in the spec. Tell the learner the grading command is not run now: the first command runs the calls and grades them, and the grading command is for step 5, where it grades the saved calls again for free after a fix to a test.

## Beat 27 · Run everything, and gate 3

Say first: this calls the API for every row, so it costs credit; the learner's own run will show its time and size, and you give no number you have not read. The learner pastes the first command into the BUILD pane's terminal.
Say aloud while it runs: "[N] simulated calls against the real agent. Code grades each one on the data and the tool log. Wording is on the unchecked list, and I read one call for that."
When it is done, read the saved calls. Run the grade-only command yourself only if Claude said in beat 26 that it makes no API call and you can run commands; otherwise the learner runs it and pastes the output. Tell the learner how to read it: one line per row with PASS, FAIL or ERROR; under a FAIL, the line that gives the reason; below the rows, the list of things code did not check. Of that list say only: "Code did not check these. You read one call for them in the next beat." Quote the FAIL lines and their reasons exactly. Give the count from the lines you read, and say so if the table prints no count line itself. Leave out a ✓ line that only repeats the quoted FAIL lines. This one message may run to about 170 words.
Teach, in two sentences (three when a row shows ERROR): Always: a red row does not say yet who is wrong, the agent or the test. Leave that sentence out when no row is red. Gate 3: in a round the first table is there by minute 50. In guided mode do not say whether the learner made the gate; record the minute. Explain ERROR only if a row shows ERROR, and quote its text: the row did not finish (for example a timeout), so it says nothing about the agent yet, and it is run again first.

## Beat 28a · Read one call, even when all is green

Open the saved call of a green row that writes data. If no green row writes data, take the green row with the most tool calls, say it is not a write row, and ask instead: "In which turn did the lookup run?" Show the call in two `text` blocks. Block 1, at most ten lines: the {user_role}'s and {agent_name}'s lines copied exactly and cut with "...", each with its turn number as the file counts turns. Block 2: one line per entry of the saved tool log, as JSON on one line, with the same keys, quotes and values as in the file; you may replace a nested part with "...". Write nothing else on those lines. Shape, with made-up values: `{"turn": 3, "tool": "change_check", "args": {"id": "A-1"}, "result": {"ok": true, "readback": {...}}}`. Say in one line above the blocks that they are shortened where they show "...". Under the blocks you may say what the keys mean. Do not say which tool ran in which turn, what it wrote or where the yes sits: that is the answer to the THINK question, and it comes after the learner has answered. If it is not plain how the file counts turns, say so in one line.
THINK: "In which turn was the check, and in which the commit?" If the call shows a fault the table did not catch (a reply that begins with a note to itself, a guessed cause, a detail the data does not hold), ask the question first and name the fault only after the learner answers; step 5's opening says what follows.
Teach, at the top of this same message, in place of an introduction of your own: "Always: the table says where a call ended. It does not say what was said on the way." If the call shows a fault, give only the "Always" sentences here and keep a "This case" sentence for the message that names the fault.

## Beat 28b · Commit the tests

When the learner has answered, confirm in two sentences, and keep the two kinds of rule apart. The code rule, if their `tools.py` has it as beat 13 asked: the commit goes through only after a check for the same item in an earlier {user_role} turn. The prompt rule: {agent_name} asks for the yes. Do not say the code waits for a yes. Do not say a call "wrote nothing" unless the saved result says so. Then, in the BUILD pane, send:

```text
Commit with the message "Step 4: tests and the first full table".
```

You check: `git log` shows the commit, and `git status --short` no longer lists the test file. The saved calls may be in the commit or not: both are fine. Without this commit, `git diff` shows nothing after the fix in beat 31.
