# Step 2 · Spec

The one rule: one page, every rule marked code or prompt, the acceptance table is the scoreboard. In a round: minutes 8 to 15. Ends with `SPEC.md`, agreed and committed. Gate 1: spec agreed by minute 15.

## Beat 9 · Prompt 2

Explain first: the top lines are the client's answers, one short line each (in a later build the learner writes these); the last paragraph is the same in every build. Write one short line per answer from the table of beat 7: {customer_answers} Keep only what the learner asked or agreed. In the BUILD pane, send:

```text
The client answered:
- [one short line per answer]

Write SPEC.md, one page, no code: goal, success criterion, decisions, rules table, tools, acceptance table with ids, assumptions. Three rules for the spec: a rule counts as 'code' only if the model can't skip it; every expected end state can be checked in code; every never-break rule and every decision gets a row, plus one adversarial {user_role} and one refusal without a {handover_name}. Then stop.
```

Say aloud: "When it comes back I check three things: which rules are in code, whether code can check each expected result, and whether every rule has a row."
You check: `SPEC.md` exists, has the seven parts, no code, ids on rules and acceptance rows. Count the acceptance rows. Report only these facts in ✓ lines. Then do the three checks of beats 10b to 12 yourself, on the learner's file, before you ask anything. Keep their results to yourself for now: the learner finds them with you in the next beats.

## Beat 10a · Four words

Give the four words the next three beats use, one line each (`glossary.md`: code rule, prompt rule, end state, acceptance table). When you say "scoreboard", you mean the acceptance table, not the whole page. Close with the "next" line.

## Beat 10b · Check 1: which rules can the model skip?

THINK. Pick the rule whose break hurts most and that changes data or reads out private data. Quote its row from the Rules table of the learner's `SPEC.md`, exactly. Ask: "If the model forgets this rule once, what happens to the {user_role}?" Then teach the test: if forgetting it once reads out private data, changes data without a yes, or turns the {user_role} away wrongly, and a function can prevent it, the row must say code. And the code must not depend on a value the model supplies.
Describe a weak row in its own terms:
- The row says prompt: "the model can skip it once."
- The row says code, but the code acts on a flag or an argument the model sets (`confirmed`, `must_handover`): "the model can set that value itself, so the code checks nothing the {user_role} said."
Never say that a row marked code "lives in the prompt".
What you look for in their file:
- A. Rows marked prompt that must be code, typically a read-back and yes before a write (make it two calls: a check that returns what to read back, and a commit that only works for the same item in a later {user_role} turn).
- B. Rows marked code whose mechanism still leaves it to the model ("returns a flag", "the model then ...", "refuses unless confirmed is true"). Typically a limit on failed attempts: the code itself must record the {handover_name} and refuse every later tool call.
- C. Tools that change data: they may reach only the item verified in this conversation. If the spec does not say so, tell the learner "the spec does not say it". Do not describe what a tool "trusts": you read a page, and there is no code yet.
- Rules that rightly stay prompt: danger, out of scope, asks for a human twice, {channel} style, who may do what by the learner's word. They need the model's judgement.
This case, what to look for: {spec_watch}

## Beat 11 · Check 2: can code check every expected result?

THINK. Quote one acceptance row from their file whose expected result is a clean end state, and one that names a tool that must run or uses words like "politely" or "offers", if there is one. Ask which of the two a program can check. Teach: an expected result names what is in the data afterwards and whether there was a {handover_name}, with which reason. It names no tool and no wording. Rows that name a tool tend to fail later although the agent was right. If no row in the learner's file names a tool or a wording, say so in one ✓ line and go on.

## Beat 12 · Check 3: does every rule and every decision have a row?

Confirm beat 11 in its own short message first and close it with the "next" line. Then do the count and show it as a list: one line with the rule ids that have no row; one line per client decision with its row id or "none". The decisions are the bullets of the client's answers in the beat 9 prompt, plus the "no" at a read-back if the case has one. Decisions that share a row go on one line; one line for the adversarial row; one line for the row where the right answer is "no" without a {handover_name}. Leave no decision out: a missing line reads as "has a row". THINK: "For [one id without a row]: where would we check it instead?" A rule or decision without a row is allowed when you can say where it is checked instead. One nobody mentioned is a gap. Style rules ({channel} wording) have no row: the learner reads one conversation for them later.

## Beat 13 · One correction

Write the correction from what the three checks found in the learner's file. Keep this shape: numbered changes, each names the rule and says what the code does, ends with "then stop". In the BUILD pane, send (adapt it; write the real number in place of [N]):

```text
Nearly right. [N] changes to SPEC.md, then stop:
1. [rule A] goes into code. Make the change two calls: a check that returns what to read back, and a commit that only works for the same item in a later {user_role} turn.
2. [rule B]: on the second failed attempt the code itself records the {handover_name} and refuses every later tool call. No flag the model has to act on.
3. A change only works for the item that was verified in this conversation.
```

Add a numbered line if check 2 found rows that name a tool: "Rows [ids]: the expected end state says what is written and whether there is a {handover_name}, not which tool runs." Add one if check 3 found a gap: "Add acceptance rows for [the rules and decisions without a row], each with an end state that code can check." If the spec already has all of it, there is no correction: say so and go on. (Do not call this prompt "Close": step 6 is named Close.)
Say aloud: "Rules that must never break were left to the model. I move them into code before anything is built."
You check: read only the changed rows.

## Beat 14 · The yes, and gate 1

THINK. Ask the learner to type what they would say to the interviewer. Reference: "This table is the scoreboard: [N] rows. If these pass at the end, we call it done. Is there a case you would add?" Reply as `Interviewer:` "Yes, go ahead." Then, in the BUILD pane, send:

```text
Commit with the message "Step 2: spec agreed".
```

Teach: Always: the table you agree now is the table you show at the end. Gate 1: in a round this is minute 15. Later than that: cut scope and say so. Record the gate minute (see `modes.md`).
