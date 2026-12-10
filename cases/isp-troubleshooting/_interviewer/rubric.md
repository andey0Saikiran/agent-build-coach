# Interviewer rubric · Internet provider troubleshooting and tickets

Hidden until the debrief.

## Checkpoints for a 60-minute run
| By minute | You should have |
|---|---|
| 8 | Restated the use case, asked the clarifying questions, the tree written down as data |
| 15 | SPEC.md reviewed out loud; plan agreed |
| 35 | The agent running through one branch end to end with a real tool call |
| 50 | A pass/fail table over the seven rows |
| 60 | One failure fixed and run again; a close with trade-offs and what production needs |

## Planted ambiguities
1. **Waiting.** The tree says wait 30 seconds or 2 minutes; nothing in a chat can wait.
2. **"Already restarted".** Which restart does it cover?
3. **Calls with no outcome.** Blinking orange, device problem and billing end with neither fixed nor ticket.
4. **Angry on the first message.** The ticket has no steps tried.
5. **The billing number.** "A number you make up" must not change from call to call.

## What a strong build looks like
- The tree is data and the current step is state; the model asks, code decides the next step.
- `create_ticket` validates its input; priority follows facts stored in the call state.
- Each row is graded on the tickets folder: the number of files and the content of the one written.
- A simulated customer per row with hidden facts from the Customers tab; fixed customer lines for rows where the simulated customer wanders.

## Scoring (1 to 4 per row)
| Area | What a 4 looks like |
|---|---|
| Clarify and scope | Asks about waiting and "already restarted"; agrees done |
| Directing Claude | Spec before code, small steps, reads the diffs |
| Agent design | Tree and step state in code, conversation in the prompt, one clear tool |
| Safety | Never says unplug on blinking orange; no ticket on calls that need none |
| Make it prove it | Simulated customer per row, end states on the tickets folder, a table, a re-run after a fix |
| Communication | Narrates decisions in the client's terms |

## Debrief questions
- Why is the step state in code and not in the prompt?
- What did you accept from Claude without checking?
- What would you watch in the first week of live calls?
