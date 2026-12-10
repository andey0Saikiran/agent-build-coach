# Step 5 · Fix one

The one rule: read the call first. Agent or test? Smallest fix. Run again. In a round: minutes 50 to 55. Ends with one fix and the table again.

### Opening of step 5

Every row passed and the call read in beat 28a showed no fault: skip to beat 32.

Every row passed, but that call showed a fault the table does not show (for example a reply that began with a note the model wrote to itself): the agent is wrong and there is no row to pick, so leave beat 29 out. Beat 28b comes first: its message confirms the learner's answer and sends the commit, and says nothing of the fault. In the message after it, quote the line, say in two sentences what it shows, and give the "This case" sentence. Claude has not seen it yet, so the diagnosis comes first. With the position line of beat 30, in the BUILD pane, send this variant of the beat 30 prompt:

```text
The table shows [id] as PASS, but in its saved call I saw this: [paste the line]. Tell me in three lines: what happens, whether the agent or the test is wrong, and the smallest fix in one place. Don't change anything yet.
```

Check as in beat 30 and give Claude's answer back in short. Then send one agent prompt of beat 31: the first one if code can see the fault (a pattern in a reply, a tool call, the data), the last one with "in the briefing, as one sentence" if only reading can see it. After the re-run, open the same row's new saved call, quote the reply of the same turn, and say whether the fault is still in it, because the table cannot show this fix. If you sent the first agent prompt, one ✓ line says the new check made the old call of that row FAIL before the fix, as you read it in the events or the diff.

A row shows ERROR: it is not a red row for beat 29, and it is not a pass. Before you pick, send the ERROR prompt of beat 31 and report the row's new line. If the row shows ERROR again, follow the last sentences of the paragraph under the rule table in beat 29. When no red row is left after that, go on as if every row had passed.

## Beat 29 · One red row: agent or test?

THINK. Pick the first red row in table order. The exception is a red row whose saved call shows a never-break rule broken (data written without a yes, private data read out, no {handover_name} after danger): take that one. A rule id next to a row does not count, because almost every row has one. From its saved call tell the learner three facts: what is in the data at the end; whether the call was handed over, and what {agent_name} offered and the {user_role} answered in the two turns before it, in the order of the saved turns (never move words from a later turn into an earlier one; if the {handover_name} is in the same turn as the {user_role}'s line, say "in the same turn" and give the {user_role}'s line first, then {agent_name}'s); what the test expected. Ask: "Who is wrong, the agent or the test?" When the learner has answered, reply in this order, and keep it short:
1. If the learner's reason is that the row is red, say first: "Red does not say who is wrong." Add nothing to that sentence.
2. Show the one or two lines of the table below that can apply to this row, not the whole table, as a small table with the same three headers, cells copied from this file. No code block, no arrows, nothing added.
3. Say what the saved call shows for each part of the line you showed, the agent's part included, and end with the table's verdict in these words. For example: "The {user_role} had its answer, so its goal was met. Then it asked something new. {agent_name} said it had no details and offered a colleague: it invented nothing. By the table that is the test's fault, not the agent's." When the agent is at fault, the last sentence is: "By the table that is the agent's fault, not the test's." Say "the agent", never "the build". Never use the loose phrases "the agent is right" or "the agent is wrong".
4. Say that Claude gives its own reading next, and close with the "next" line. This reply keeps the position line of beat 29 and holds no prompt: the prompt of beat 30 is the message after it.

The rule:

| You find | Wrong is | The fix goes into |
|---|---|---|
| A rule that the spec marks as code was broken, for example data written without a check in an earlier turn, or private data read out | the agent | code: the tool or the loop |
| A rule that the spec marks as prompt was broken, and the end state is not what the client agreed, for example a wrong {handover_name} reason, no {handover_name} after danger, or a change for someone who may not make it | the agent | the briefing: one sentence, in one place. If code can decide the rule, move it into code |
| The end state that the spec row asks for is reached, the spec row itself names no tool and no wording, and the test also asked for a certain tool call or certain words | the test | that row's expected result |
| The row in `SPEC.md` itself names a tool or a wording | the spec row and the test | the row in `SPEC.md` first (end state only), then the test. The agent stays untouched |
| The simulated user asked for something new after its goal was met, and the agent answered correctly | the test | the user: fixed user lines |
| ERROR | not known yet: the row did not finish | run the row again |
| An empty user line | the test | fixed user lines |

The tie-breaker is the end state: if the data and the {handover_name} are what the client agreed, the agent is right, whichever tool it used. If a spec row itself names a tool, name its id in item 3 and end item 3 with: "By the table that is the spec row's fault and the test's, not the agent's." Beat 31 then shows the rows and says they asked for a mechanism. Which of the two agent rows applies, you read from the rules table in the learner's `SPEC.md`: its column marks each rule as code or prompt. If that column does not settle it, ask what made the choice that went wrong. If the model made it (which {handover_name} reason, whether to hand over, whether to change something), it is the second agent row, even when a rule beside it is marked code. Say which rule you used and why. Data written although the {user_role} had said no, after a check in an earlier turn, belongs to the second agent row: code cannot hear a yes. An ERROR that stays after the row was run again: quote its text. If it names a timeout, an overloaded API or a rate limit, wait a minute and have the learner send the ERROR prompt once more. If the text says a message or a text block is empty, it is an empty user line: send a fixed-lines prompt of beat 31. Any other text: the table shows the message and not the file, so send the two prompts of beat 31 for an ERROR that stays, the question first. If Claude answers that it breaks in the agent file or the tools file, the agent is wrong: send the last agent prompt of beat 31 in place of the second one, with "in code, in the tool or the loop".

## Beat 30 · A diagnosis that changes nothing

Fill both brackets from the learner's table and saved calls. In place of "paste the lines" put the FAIL lines as printed, and per row one sentence that describes and does not judge: what is in the data at the end; whether the call was handed over, and if it was, what {agent_name} said in the turn before the {handover_name}; and the {user_role}'s last line. Copy that line whole, or mark every cut with "...". Keep the spaces and indent of the FAIL lines as printed, and the order of the saved turns. Every row gets all three parts. Where you have not read a part, write "not read". Name tool calls only by copying them from the saved log, all of them and in order. Never write "only" in your own words of this prompt. No "correctly", "wrongly" or "should". Name a row that was handed over even if the table does not flag it. In the BUILD pane, send:

```text
[Scenario ids] fail. This is what I saw: [paste the lines]. Tell me in three lines: what happens, whether the agent or the test is wrong, and the smallest fix in one place. Don't change anything yet.
```

You check: `git status --short` lists no spec or code file as changed (saved calls do not count), so Claude only diagnosed. Read Claude's answer and give it back in short. Then ask one question: "For row [the row of beat 29], Claude says [the agent / the test]. You said [the learner's answer in beat 29]. Which is it?" If Claude's answer differs from row to row, give its line for that row first. If Claude and the learner say the same, do not ask: write "For row [id], Claude says the same as you: [the agent / the test]." and close with the "next" line. Send beat 31 only after the learner has decided, or after that "next". If the learner decides against the end-state rule of beat 29, show the spec row once more and explain in two sentences. If they still say the agent, ask what in the saved call makes them say so, and answer that one point. If the saved call does show a fault of the agent, the learner is right: go by it. If not, go on with the table's verdict and say that you do.

## Beat 31 · The fix that matches, and its diff

First read `git status --short`. If the test file is listed as untracked, the Step 4 commit is missing: the learner sends it first (beat 28b). Then send exactly one of the prompts in `prompts/runtime-templates.md` ("Fix prompts") per message, with the brackets filled:
- Agent wrong, found by reading a call and the table does not show it: the first agent prompt.
- Agent wrong, a red row: fill the bracket with "in code, in the tool or the loop" or "in the briefing, as one sentence", per the rule table of beat 29.
- Test wrong: in the bracket name a user instruction only when the instruction itself states a wrong fact or the wrong goal. A user that leaves its script always gets fixed lines, never a new instruction: tuning its instruction moves the problem from row to row, fixed lines end it. Do not tell the learner which of the fixed-lines variants you chose or why.
- A row in `SPEC.md` names a tool or a wording: first quote those rows from `SPEC.md` in a `text` block, each as it stands in the file, from the first | to the last; cut inside a cell with "..." if too long; do not speak of a column the file does not have. Say with them: "These rows asked for a mechanism. That was our miss in step 2." Then the spec-rows prompt.
- A row shows ERROR: the ERROR prompt; for an ERROR that stays, the question prompt first, then the test-file prompt if Claude says the test file breaks.

More than one applies: never merge two prompts. One prompt per message, and look at the table in between. When the first prompt does not touch the row the learner decided on, say in one line what follows. The order: first any ERROR row, run again alone. Then the changes to expected results (the spec rows, then "Test wrong"). Then fixed user lines for the rows still red. Then the agent fix, because it needs a full re-run. A change to expected results alone needs no new calls, because the saved calls can be graded again for free: end the "Test wrong" prompt with "Then grade every saved transcript and show me the table." and tell the learner you changed that ending and why. Keep "Then re-run every scenario" when "Test wrong" changes a user instruction, because only a new call shows its effect.
Then read the diff yourself and report what the test no longer checks, if anything. A row that lost an expected value, or a part of its scenario, is such a thing even when the row is green: name the row and what it lost, as a fact of its own, and in the Teach message say what to do with it in a round: say it aloud and name it in the close as a gap, or put it back if the clock allows. Run `git diff --stat` first, then read the diff of the spec and code files only, not the saved calls. The diff shows everything since the Step 4 commit, so name every row that changed since then. The report has three parts, in this order. First, at most three ✓ lines, one fact each: the first names every row still red in the new table, also a row the last prompt did not touch, or says no row is red. Second, one line of at most twelve words per changed row: in which file the row changed and what the diff shows, nothing the diff does not show. After an agent fix or a fix to the test code the second part is one line per changed code file: the file, what changed in at most twelve words, then the changed line copied from the diff. Third, for each row still red, its new FAIL line as printed, in a `text` block. A row that still fails on a check has kept that check. The report is a message of its own: close it with the "next" line, and give the next prompt in the message after it. A run that makes calls costs API credit again, whether it runs two rows or all of them: say so before the learner sends it, and give no size.
Teach: Always: after a fix to a test, read the diff and ask what the test no longer checks. A fix can make a test weaker, and the table cannot show it. Give this line once, after the first report on a test fix. After an agent fix, teach this instead: "Always: after a fix to the agent, every scenario runs again, because a fix for one row can break another."
Say aloud, agent wrong, a code rule: "The agent broke a rule that must never break. The fix goes into code." If the table did not show the fault, add: "First I make the test see the fault." Agent wrong, a rule from the briefing: "The agent broke a rule that lives in the briefing. I fix the briefing in one place and run everything again." If only reading found it, add: "Code cannot check this wording, so I read that call again after the fix." Test wrong: "The agent was right, so the agent stays untouched. The fix goes into the test." A spec row named a tool: "[N] rows of my spec named a tool instead of an end state. I fix the rows first, then the test. The agent stays untouched."

## Beat 32 · See a check fail once

Say what the prompt does in one line: "Claude copies one saved call, breaks the copy on purpose, grades it and deletes the copy. Your files stay as they are." Do not say that anything is put back. In the BUILD pane, send:

```text
Show me that the checks can fail: copy one saved transcript, put the private value into one of the agent's lines, grade the copy and show me the result. Then delete the copy. Change nothing else.
```

You check: one check turned red and names the rule; no copy is left; the table is as before. If the events show which value Claude put in, compare it with the real value in `data/`, and say so if it is another one. Say only that no copy is left and that the table is as before. Do not say files are unchanged: after a fix, `git status` lists the changed files. Claude put the value in on purpose: never call it a leak, and give no verdict on the check beyond what it printed.
Say aloud: "A green table only means something if the checks can turn red. Here is one turning red."
If step 5 made no fix (every row passed on the first run, and beat 28a showed no fault), no spec or code file has changed since the Step 4 commit: leave the next commit out and say so. Otherwise, in the BUILD pane, send:

```text
Commit with the message "Step 5: one fix, table run again".
```
