# Step 1 · Understand

The one rule: restate the goal, ask only questions that change the design, agree what "done" means. In a round: minutes 3 to 8. Ends with the client's answers.

## Beat 4 · The learner reads the brief first

THINK. Show the first tab of `problem.md` (the brief) as a table, rows unchanged (this once, a long quote is fine). Ask: "In one line, in your words: what does the client want {agent_name} to do?" A full answer names the jobs the brief gives: usually answer a request, change something when the rules allow, hand everything else to a human. Confirm or add what is missing.
Teach: Always: your own reading comes first. Claude's reading is a cross-check.

## Beat 5 · Prompt 1

In the BUILD pane, send:

```text
Read problem.md. Restate the use case in five lines, then list the questions that would change the design, six at most. No code.
```

Say aloud while it runs: "Before any design I want two readings of the brief: Claude's and mine."
You check: five lines and at most six questions, no code and no files.

## Beat 6 · Which questions are worth asking?

THINK. Quote Claude's questions in short form with their numbers. Ask: "An interviewer gives you time for about five. Type the numbers you would ask." Then judge each pick with one test: would the answer change what gets built? Then give the tool for any brief, the six gaps, and say which ones Claude's list missed in this run:
1. Today's date, and how days count.
2. Who is {user_role}, and who may do what.
3. What makes a case eligible.
4. What a change writes.
5. What a {handover_name} looks like.
6. What must never be said.

This case: the brief leaves these open on purpose: {open_points}. Say which of them Claude's list missed. A question such as "text or real speech?" does not change today's build: assume text chat and say so.

## Beat 7 · You are the client

Say: "Ask me now, as you would ask the interviewer. One message, your own words." Answer only what was asked, as `Client:`, from this table:

{customer_answers}

Then, as the coach: name any open point the learner did not ask, and give the client's answer for it. For a question the table does not cover: "Make an assumption, write it in the spec, and tell me."
Say aloud: "For everything else I'll make an assumption and write it in the spec, where you can correct it."

## Beat 8 · Agree what "done" means

THINK. Ask the learner to type one sentence that starts "Done for today means". Reference: {done_sentence} Reply as `Interviewer:` with a yes, or one small change.
Teach: Always: agree the target before the spec. In a round this is about minute 8.
