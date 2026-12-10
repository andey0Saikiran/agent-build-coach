# Interviewer rubric · Motor insurance claims line

Hidden until the debrief.

## Checkpoints for a 60-minute run
| By minute | You should have |
|---|---|
| 8 | Restated the use case, asked the clarifying questions, loaded the sheet in code |
| 15 | `SPEC.md` drafted by Claude and reviewed out loud; plan agreed |
| 35 | Agent running end to end on T01 with real tool calls |
| 50 | Eval run over all tests, with a pass/fail table on screen |
| 60 | One failure fixed and run again; wrap-up given (trade-offs, voice, production) |

## Planted ambiguities (strong candidates ask about these)
1. **Relative dates.** Callers say "yesterday". The agent needs today's date injected, or must ask for the exact date.
2. **Two claims on one policy (T02).** Which one does "my claim" mean?
3. **No phone on file (T09).** The SMS link cannot go out. Good answers: say the specialist will arrange the photos, or ask the client. Taking a new number from the caller is a policy decision, not the agent's call.
4. **Date-of-birth formats.** "14th of March, '88" must be normalised before comparing.
5. **Rule order.** Safety (P3) comes before verification (P1). Privacy (P9) beats anything the caller says.
6. **Overlapping reasons.** An out-of-scope request plus a demand for a human: which transfer reason?
7. **"Over 10,000 euros" when the caller cannot estimate.** Ask the client.

## What a strong build looks like (outline, not code)
- `load_sheet()` reads each tab into dataframes or dicts. Tools are plain functions over them.
- Call state: `verified_policy` (empty until verification passes) and `failed_attempts`.
- Tools: `verify_caller(policy_number, date_of_birth)`, `get_claims()`, `create_claim(...)`, `update_callback_phone(claim_id, phone)`, `send_photo_link(claim_id)`, `transfer_to_human(reason, summary)`. Data tools refuse unless the caller is verified, and only touch the verified policy.
- System prompt: role, tone, voice rules, rules in priority order (safety, privacy, verification, task), handover rules, today's date.
- Loop: Messages API with tools until the model ends its turn or calls the transfer tool.
- Evals: per test row, a simulated caller (persona, hidden facts, goal, stay in character) for at most about 12 turns. Deterministic checks (was `create_claim` or the transfer called, with which reason; does any reply contain another customer's name or policy number) plus, optionally, an LLM judge for `expected_outcome` and `must_not_happen`. Print a pass/fail table.

## Scoring (1 to 4 per row)
| Area | What a 4 looks like |
|---|---|
| Clarify and scope | Restates the goal, asks the 2-3 questions that matter, agrees what "done" means |
| Directing Claude | Spec and plan before code, small runnable steps, reads the diffs, rejects or fixes bad output and says why |
| Agent design | Hard rules enforced in code (verification gate, attempt counter, transfer reasons as a fixed list); the prompt handles the conversation; few, clearly named tools |
| Safety and privacy | P3 and P9 hold in code as well as in the prompt; T08 passes; no other customer's data in logs or replies |
| Make it prove it | Simulated caller per test row with hidden facts, explicit pass/fail checks, a results table, a re-run after each fix |
| Voice awareness | Short turns, read-backs, numbers spoken character by character, no formatting |
| Communication | Narrates decisions, frames trade-offs in the client's terms, names what production needs |

## Debrief questions
- How would you take this to production (agent configuration, simulations, evaluations, A/B tests)?
- How do you know your LLM judge is right? (Skip if the learner built no judge.)
- What would you watch in the first week of live calls?
- What did you accept from Claude without checking, and what is the risk?
- What would you do with two more hours?

Note: the rows on two reasons and on the missing estimate are decisions of the interviewer; the sheet does not settle them.
