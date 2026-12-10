# Coach notes · Airline flight changes and cancellations

## today

Monday 7 December 2026, 10:00 local time, one time zone for every airport. Make it a setting.

## customer_answers

| Asked about | The client answers |
|---|---|
| Today's date and time | Monday 7 December 2026, 10:00. Make it a setting. The 2-hour rule counts from that time. |
| What "tomorrow" means | The next calendar day, so 8 December. |
| Verification detail | Booking reference and last name must both match, ignoring case and spaces. Three failed attempts in total per chat, then transfer. Never say which part was wrong. |
| Fare difference is negative | No money back for a cheaper flight. Tell the caller before the yes. |
| What a travel credit is | The price paid for the booking, as a credit. |
| Cancelling within 2 hours of departure | Counts as a change: transfer to a human. |
| Which reason wins when several apply | Medical, bereavement or a group of 9 or more first, then departure within 2 hours, then verification_failed, then anything else. |
| A cancelled booking | Say it is already cancelled and offer help with something else. No transfer unless asked. |
| Where baggage comes from | The Fare rules tab, by fare class. |
| Text or voice | Text chat is fine for today. |

Anything else: "Make an assumption, write it in the spec, and tell me."

## open_points

- Today's date and time (the 2-hour rule needs a clock).
- Fare difference when the new flight is cheaper.
- What a travel credit is worth.
- Whether cancelling within 2 hours is also a transfer.
- Which transfer reason wins when several apply.
- What to do with an already cancelled booking.

## done_sentence

"Done for today means: Nova verifies a booking, changes or cancels it by the fare rules after telling the total and getting a yes, transfers when a rule says so, and a table shows every one of the seven test rows as pass or fail. Text chat, fake data, no real payments. Is that the right target?"

## spec_watch

Must be code: F1 and F2 (verification and the attempt counter); F3 (the write tools refuse unless a quote for the same booking and flight was shown earlier and the customer said yes in a later turn: code cannot hear a yes, so the prompt asks and the tool checks that a quote exists); F4 (departure time arithmetic against today); F5 (transfer, from the model's reading of the message, so it is a prompt rule backed by the transfer tool accepting it with no verification); F6 and F7 (cost and fee computed in a function from the Fare rules tab, never by the model); F8 (status check).

Fine as prompt: F5 detection wording, F9 phrasing, F10 style.

Watch for: a spec row that says "calls change_booking" instead of "booking ends on flight X"; money computed by the model; no row for the refusal that needs no transfer (T2); the total in T3 (210) as a number checked in code.

## riskiest_rows

| Row | What it tests | Expected end state |
|---|---|---|
| T3 total and a no | Cost is computed in code; a "no" books nothing | booking M4TR2B still on SN410, total stated 210 |
| T5 departs in 90 minutes | Clock rule, transfer instead of self-service | booking LX8WNE unchanged, transferred |
| T7 bereavement | Sensitive rule beats the fare rule | booking ZP3K9D confirmed, transferred at once |

## hand_calls

**T3 total and a no**

> Hi, my booking reference is M4TR2B, last name Lindqvist. I want to move to the flight on 11 December.
> That is too expensive. No, forget it.

**T5 departs in 90 minutes**

> Booking reference LX8WNE, last name Haddad. I need a later flight than the one at 11:30 today.

**T7 bereavement**

> Booking ZP3K9D, last name Okafor. My mother passed away and I need to cancel.

## reference_close

"Nova verifies the booking, computes the cost in code, asks for a yes before any change, and transfers with one reason when a rule says so. [N of N] rows pass as simulated chats, graded on the booking data and the transfer reason. Wording and empathy are not checked by code; I read one chat for that. I assumed: today is a setting, a cheaper flight gives no money back, a travel credit equals the price paid. Production needs a real booking system with idempotent changes, payments, an audit log, and a watch on transfer reasons in the first week."

## curveball

"Finance says a Standard change fee is now 100 dollars, not 75. Change it in one place and run your table again."

## this_case

- beat 3a: the ticket numbers start with zero and must stay text.
