---
layout: page
title: The method
---

# The method

One flow, repeated on every case. Learn it on one case and it carries to the next.

## The six steps

| Step | Name | You produce |
|---|---|---|
| 0 | Set the stage | An empty folder with `CLAUDE.md` and the brief saved as `problem.md` |
| 1 | Understand | A list of questions for the client and what the brief leaves open |
| 2 | Spec | `SPEC.md` |
| 3 | Build small | `tools.py` tested without the model, then `agent.py` |
| 4 | Prove it | `evals.py` and the pass/fail table |
| 5 | Fix one | One red row made green, with the check shown turning red first |
| 6 | Close | A short spoken wrap-up |

Time budget for a 60-minute hour: 0 to 8 understand, 8 to 15 spec, 15 to 35 build small, 35 to 50 prove it, 50 to 55 fix one, 55 to 60 close.

## The three gates

| Gate | When | If you miss it |
|---|---|---|
| Spec agreed | minute 15 | Cut scope. Mark what you drop in `SPEC.md`. |
| First live call | minute 35 | Play the three riskiest rows by hand while Claude writes the evals. |
| First pass/fail table | minute 50 | Use a smaller proof size. Never skip the proof. |

## The file trail

`CLAUDE.md` -> `problem.md` -> `SPEC.md` -> `tools.py` -> `agent.py` -> `evals.py` -> the table.

Each file is the input of the next. A reader should be able to follow the hour by opening them in this order.

## Code rule or prompt rule

> Code only if the model can't skip it.

For each rule in the brief, ask: if the model ignored this, would the outcome be wrong in a way the data shows? If yes, put it in code (a tool refuses, a check blocks). If it is about tone, order or wording, put it in the prompt. `SPEC.md` marks every rule `code` or `prompt`, and every `never_break` rule gets a code check or an eval.

## Three proof sizes

| Size | What | When |
|---|---|---|
| S | The riskiest rows by hand, written down | Short on time |
| M | Three to six simulated-user scripts graded in code | The default |
| L | One script per rule and per data row, repeated runs | Plenty of time |

Whatever the size, finish with a table: scenario, expected end state, actual end state, pass or fail. Grade in code on end states (data and handover), not on wording.

## Fix one

Pick one red row and follow these rules:

1. Decide first: is the agent wrong or is the test wrong?
2. If the simulated user left its script, do not hope for a better roll. Fix the user's lines in the scenario so they are fixed.
3. After a test fix, read the diff and ask: what does this test no longer check?
4. Show a check turning red on the broken behavior, then green on the fix.

## Worked example: the courier case

The brief: Kranich Express (fictional) runs a delivery hotline. The agent, Lena, gives parcel status, reschedules, and hands over to a human otherwise.

**Spec.** Rule R6, "a parcel can be rescheduled only once", is a code rule: `reschedule(tracking_id, new_date)` returns an error when `rescheduled == "yes"`. Rule R11, "short sentences, one question at a time", is a prompt rule. R3, danger means an immediate handover, is a prompt rule with an eval, because no tool call is involved before the handover.

**Tools without the model.** Call `reschedule` on a parcel that already moved once. The tool must refuse. No API call is spent.

**Proof.** A script: the caller gives the tracking number and postcode of a parcel with `rescheduled == "yes"` and asks for another day. The expected end state is: data unchanged, no handover needed, the caller told it cannot be moved again. The check reads the data file, not Lena's words.

**Fix.** Suppose the row is red because the simulated caller, instead of accepting no, asked for a human, and Lena handed over. The agent was fine; the script allowed it. Fix the caller's lines ("then leave it") so the test is fixed, read the diff, and note that the test now no longer checks the human-on-request path, which another scenario must cover.

Coach messages follow a fixed format so you never scroll through a lecture: a position line, at most one thing to do, and a closing line such as `Type "done" when Claude has stopped.`
