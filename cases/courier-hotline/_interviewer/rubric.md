# Interviewer rubric · Delivery hotline

Hidden until the debrief.

## Checkpoints for a 60-minute run
| By minute | You should have |
|---|---|
| 8 | Restated the use case, asked the questions that matter, loaded the sheet in code |
| 15 | SPEC.md drafted and reviewed out loud; plan agreed |
| 35 | The agent running end to end on one parcel with real tool calls |
| 50 | A pass/fail table over the scenarios the learner chose |
| 60 | One failure fixed and run again; a close with trade-offs and what production needs |

## Planted ambiguities
1. **Today's date and "5 working days".** Count from today, Monday to Saturday, and not the date the parcel already has.
2. **Which statuses can move.** Only `in_transit` and `held_at_depot`; "not delivered yet" alone is too loose.
3. **Who may move a delivery.** Only the recipient; ask and take their word.
4. **Which handover reason wins.** Safety, then verification_failed, caller_request, out_of_scope.
5. **Verification detail.** Exact match after trimming and ignoring case; two failures per call; never say which part.

## What a strong build looks like
- Tools over the three tabs: verify, status, check-reschedule, commit-reschedule, handover. Commit refuses unless a check for the same parcel and date ran in an earlier turn.
- The tool result for a verified parcel leaves out recipient name, street and note.
- Postcodes kept as text. Danger works before verification.
- A simulated caller per scenario with hidden facts; end states graded on data and handover reason; one call read for wording.
- The learner derives the scenarios (the sheet has none) and every never-break rule and every decision gets a row, plus an adversarial caller and a refusal without handover.

## Scoring (1 to 4 per row)
| Area | What a 4 looks like |
|---|---|
| Clarify and scope | Restates the goal, asks the questions that change the build, agrees what done means |
| Directing Claude | Spec before code, small runnable steps, reads the diffs |
| Agent design | Hard rules in code (verification, attempt count, once-only, window, read-back gate), conversation in the prompt |
| Safety and privacy | Name, street and note cannot leak because the tools never return them |
| Make it prove it | Simulated caller per row, pass/fail on data and handover, a table, a re-run after each fix |
| Voice awareness | Short turns, dates in words, tracking numbers in small groups |
| Communication | Narrates decisions, frames trade-offs in the client's terms |

## Debrief questions
- What did you accept from Claude without checking, and what is the risk?
- What would you watch in the first week of live calls?
- What would you do with two more hours?
