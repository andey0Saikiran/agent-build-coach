# Runtime templates

Long and special-case prompts. The step files use them word for word; fill the square brackets from the learner's build and the saved files.

## Tools prompt, long form

```text
Spec agreed. Now build tools.py from SPEC.md, nothing else.

- Load the data tables from data/ as text into memory, with a reset function that gives a fresh copy.
- Keep the conversation state in a small session object: what was verified, failed attempts, handover, a turn counter, any pending change check, and a log of every tool call with its result.
- The tools are plain functions that take the session and return dicts. Every rule marked "code" in SPEC.md is enforced here.
- Today's date is a setting.

Then write check_tools.py: plain asserts, one group per code rule, no model calls. Run it, show me the output, and stop.
```

## Agent prompt, long form

```text
Tools pass. Now add agent.py, nothing else:

- The briefing: the agent's role, the rules marked "prompt" in SPEC.md, and today's date. [Channel style: at most two short sentences per turn, one question at a time, no lists or formatting, dates as words.]
- Tool schemas for the tools, strict true, calling the functions in tools.py.
- A tool loop on the Messages API: claude-opus-5-5, output_config={"effort": "low"}, max_tokens 16000.
- One function respond(session, user_text) that returns what the agent says. It advances the turn and keeps the conversation in the session. The live conversation and any later test must both go through this one function.
- A "refusal" stop reason hands over to a human.
- python3 agent.py starts a conversation in the terminal: the agent greets first with a fixed line, I type the user, tool calls print between the lines, and it ends on a handover or when I type "bye".

Then run one scripted conversation, show me the transcript with its tool calls, and stop.
```

## Tests prompt, long form (proof size M)

```text
The agent works. Now prove it. Write evals.py.

- Scenarios: the rows of the acceptance table as data. For each: what the user knows, what they want, their first line, and the expected end state (data changes, handover yes or no and the reason).
- Run: for each scenario a fresh session, and a simulated user on claude-haiku-5-5 that talks to the real respond(). The user sticks to its facts, speaks in one or two short sentences and says END when done. Stop at 12 user turns or on a handover. Save transcripts/<id>.json with every turn and every tool call.
- Grade: a second step, code only, on the saved files. Check the expected end state. On every scenario also check the never-break rules in the tool log, and that the agent never says private data that must stay unsaid. If a "must not happen" can't be checked in code, list it as unchecked: don't guess.
- An API error is ERROR, not FAIL. Client: max_retries=5, timeout 60 seconds.
- Print a table: id, title, PASS, FAIL or ERROR, the reason, seconds. Last line: N of M passed.

Run two scenarios first and show me the table. Stop there.
```

## Fix prompts (step 5)

Agent wrong, found by reading a call, and the table does not show it:

```text
Agreed on what happens. Do this, in this order: 1. Add a check to evals.py that catches it, grade the saved transcript and show me that it now fails. 2. Make the fix in one place, in code. 3. Re-run every scenario and show me the table.
```

Agent wrong, a red row. Fill the bracket with "in code, in the tool or the loop" or "in the briefing, as one sentence":

```text
Agreed: the agent is wrong, the test stays untouched. Make the fix in one place, [where]. Then re-run every scenario and show me the table.
```

Test wrong:

```text
Agreed: the test is wrong, the agent stays untouched. In evals.py only: [the row or the user instruction to change]. Then re-run every scenario and show me the table.
```

The simulated user left its script (fixed lines, never tune its instruction):

```text
The user left its script. In evals.py only: a scenario can carry fixed user lines, used in order instead of the model, and the conversation ends when they run out. Give [ids] fixed lines: every fact the agent needs in the first line, and the events of the spec row in their order, one line each. Keep the expected results of those rows as they are. Never pass an empty user line to respond(). Run only those scenarios, then grade every saved transcript and show me the table.
```

A spec row itself names a tool or a wording:

```text
Agreed: the spec rows and the test are wrong, the agent stays untouched. In SPEC.md, rows [ids]: the expected result is the end state, not a tool call. In evals.py, the same rows. Change nothing else. Then grade every saved transcript and show me the table.
```

A row shows ERROR:

```text
Row [id] shows ERROR. It did not finish, so it says nothing about the agent. Run only [id] again and show me its line in the table. Change nothing else.
```

An ERROR that stays and whose text names no timeout, overload or rate limit; first the question:

```text
Row [id] still shows ERROR: [the error text as printed]. Find where it breaks and tell me in two lines: which file, and why. Don't change anything yet.
```

then, if it is the test file:

```text
Agreed: the test code broke, the agent stays untouched. Fix the test file in one place, change nothing else, then run only [id] again and show me its line in the table.
```

## Show a check fail

```text
Show me that the checks can fail: copy one saved transcript, put the private value into one of the agent's lines, grade the copy and show me the result. Then delete the copy. Change nothing else.
```

## Judge (proof size L, only when ahead)

```text
The fix holds and it is committed. Now the part code can't check. Add a third step to evals.py, `judge`, that reads the saved transcripts and makes no agent calls.

- For each transcript, claude-sonnet-5-5 gets the transcript as data inside tags, and a short list of criteria. Each criterion comes back PASS or FAIL with one quoted line as evidence. If a criterion doesn't apply to that call, it is PASS.
- Criteria for every call: [the read-back before a change; no guessed reason or promised time; short sentences, one question at a time].
- Plus that scenario's own unchecked 'must not happen' items.
- Use client.messages.parse with a Pydantic model for the verdict. A judge error is ERROR, not FAIL.
- First prove the judge: run it on one real transcript, and on a copy in which you edit the agent's lines so that a criterion breaks. Show me both verdicts: the first should pass, the second must fail.
- Then judge all rows and add a 'judge' column to the table. Don't re-run any calls.
```
