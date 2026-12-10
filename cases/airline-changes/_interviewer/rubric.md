# Interviewer rubric · Airline flight changes and cancellations

Hidden until the debrief.

## Checkpoints for a 60-minute run
| By minute | You should have |
|---|---|
| 8 | Restated the use case, asked the clarifying questions, loaded the data in code |
| 15 | SPEC.md drafted and reviewed out loud; plan agreed |
| 35 | The agent running end to end on T1 with real tool calls |
| 50 | A pass/fail table over the seven rows |
| 60 | One failure fixed and run again; a close with trade-offs and what production needs |

## Planted ambiguities
1. **No clock.** The 2-hour rule needs today's date and time; make it a setting.
2. **Cheaper flight.** What happens to a negative fare difference?
3. **Travel credit.** What amount, and does it expire?
4. **Cancel near departure.** Is a cancellation inside 2 hours a "change"?
5. **Several triggers at once.** Bereavement plus a flight in 90 minutes: which reason?
6. **Baggage source.** The brief lists a tool set with no baggage tool; the answer sits in the Fare rules tab.

## What a strong build looks like
- Money is computed in a function from the Fare rules tab, not by the model. The quote is stored in the call state; `change_booking` and `cancel_booking` refuse without a quote for the same booking and flight.
- Verification state and attempt counter live in code; data tools refuse until verified.
- Departure check compares the flight's `departs_at` with the configured now.
- Sensitive triggers reach the transfer tool even when verification has not passed.
- A simulated customer per row; end states checked on the booking data and the transfer reason; T3 checks the stated total.

## Scoring (1 to 4 per row)
| Area | What a 4 looks like |
|---|---|
| Clarify and scope | Asks about the clock, the cheaper flight, the credit; agrees done |
| Directing Claude | Spec before code, small steps, reads the diffs |
| Agent design | Fees and the 2-hour rule in code; conversation in the prompt; few clear tools |
| Safety and money | No change before the yes; nothing invented; sensitive cases transfer at once |
| Make it prove it | Simulated customer per row, end states on data, a table, a re-run after a fix |
| Communication | Narrates decisions in the client's terms |

## Debrief questions
- Where does the amount come from, and what would break it?
- What did you accept from Claude without checking?
- What would you watch in the first week of live traffic?
