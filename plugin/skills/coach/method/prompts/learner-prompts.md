# Learner prompts: the sheet to type from

One step per prompt, and each ends with a stop. Square brackets are yours to fill. Say each prompt in your own words: the parts matter, the wording does not.

Minutes in a round: 0 to 8 understand · 8 to 15 spec · 15 to 35 build small · 35 to 50 prove it · 50 to 55 fix one · 55 to 60 close.

## Before prompt 0: the folder question

```text
Which folder are we in? Reply with the path only.
```

The answer must end in your build folder. If not, close that session and open a new one in the right folder.

## 0 Set the stage

```text
Setup only, no design yet. Convert problem.xlsx (every cell as text) to problem.md and data/<tab>.csv. Write a short CLAUDE.md: installed packages only; key via load_dotenv(), never open .env; agent claude-opus-5-5, simulated user claude-haiku-5-5, judge claude-sonnet-5-5; no temperature or tool_choice; one step per prompt, then stop; single session, so no ledger. Write and run preflight.py: one tiny call per model.
```

Check: row counts match the brief, codes kept their leading zeros, three models answer OK. Commit.

## 1 Understand

```text
Read problem.md. Restate the use case in five lines, then list the questions that would change the design, six at most. No code.
```

Look for six gaps in any brief: today's date and how days count · who is calling and who may do what · what makes a case eligible · what a change writes · what a handover looks like · what must never be said. Ask five questions at most, aloud, then agree what "done" means.

## 2 Spec

```text
The client answered:
- [one short line per answer]

Write SPEC.md, one page, no code: goal, success criterion, decisions, rules table, tools, acceptance table with ids, assumptions. Three rules for the spec: a rule counts as 'code' only if the model can't skip it; every expected end state can be checked in code; every never-break rule and every decision gets a row, plus one adversarial user and one refusal without a handover. Then stop.
```

Read the spec against the same three rules before you agree. One correction prompt, if needed:

```text
Nearly right. [N] changes to SPEC.md, then stop:
1. [rule] goes into code: [how the code makes it impossible to skip].
2. [rule]: the code itself does it. No flag the model has to act on.
3. [the missing row or the missing limit].
```

Get a yes from the interviewer. Commit.

## 3 Build small: the tools

```text
Spec agreed. Build tools.py from it: the data in memory with a reset, a session object with a log of every tool call, every code rule enforced there. Then check_tools.py: plain asserts, one group per code rule, no model calls. Run it and stop.
```

## 3 Build small: the agent

```text
Tools pass. Now agent.py: the briefing with the prompt rules and today's date from the setting, in [channel] style (short sentences, one question at a time); strict tool schemas; a tool loop on claude-opus-5-5 at low effort, max_tokens 16000; and one function respond(session, text) that the terminal chat and any later test both use. When code ends the conversation, the loop stops and returns one fixed closing sentence. Only the last step's text is spoken: nothing written before a tool call reaches the user. A refusal hands over. In the terminal chat the agent greets first and the tool calls print between the lines. Run one scripted conversation and show me the transcript with its tool calls. Stop.
```

Play one conversation yourself with `python3 agent.py`. Commit.

Look at the clock: first live call before minute 35, ask for the tests and play the three riskiest rows by hand while Claude writes them. After minute 35, prove those three rows by hand only and say which rows you did not run.

## 4 Prove it

```text
It works; now prove it. evals.py: the acceptance table as data with expected end states (what changed, not which tool ran); run each scenario against the real respond() with a simulated user on claude-haiku-5-5 that sticks to its script and ends once its goal is answered or refused; save the transcripts; then grade in code on the saved files: end state plus the never-break rules in the tool log; an API error is ERROR, not FAIL; print a pass/fail table and a count. What code can't check, list as unchecked. Run two scenarios first and stop.
```

Then run every scenario yourself. Read the riskiest transcript aloud, even when the table is green.

## 5 Fix one

First the diagnosis, nothing changes yet:

```text
[Scenario ids] fail. This is what I saw: [paste the lines]. Tell me in three lines: what happens, whether the agent or the test is wrong, and the smallest fix in one place. Don't change anything yet.
```

Then decide where the fix goes (templates in `runtime-templates.md`). After any fix to a test, read its diff and ask what the test no longer checks. Nothing failed? Break one saved transcript by hand and show the check catches it.

## 6 Close

```text
Compare what we built with SPEC.md and problem.md: what's covered, what's missing, what's risky. Five lines. Then update the acceptance table in SPEC.md with the results. Change no code.
```

Stop building at minute 55. Say it in three parts: what works, what I assumed and would confirm with you, what production needs. Then ask one question back.

## Only if you are ahead: a judge

A judge model reads the saved transcripts for what code cannot check: wording, tone, a read-back. See `runtime-templates.md`.

## While Claude works

- Say what you asked for, what you expect to come back, and what you will check when it does.
- When Claude Code asks for permission to run a command, read the command aloud, then allow it.
- Commit after every step that runs, with the step in the message.
