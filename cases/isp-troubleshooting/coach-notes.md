# Coach notes · Internet provider troubleshooting and tickets

## today

Not needed. No rule or step depends on the date. If the learner asks, pick any date and say it.

## customer_answers

| Asked about | The client answers |
|---|---|
| Waiting 30 seconds or 2 minutes | The agent only tells the customer to wait. In tests the simulated customer reports back at once. Do not build a timer. |
| "I already restarted it" | It covers the step the customer names. "I restarted the router" skips the router restart steps. A device restart is a separate step. |
| Calls that end with neither fixed nor ticket | Allowed: device problem with advice, blinking orange (check back later), billing redirect. |
| Angry or human requested: steps tried | Offer the ticket right away. steps_tried may be empty; say so in the summary. |
| Where the details come from | Ask the customer. Name, phone and address are asked once, only when a ticket is needed. |
| The billing number | A fixed fictional number set once in the config, the same on every call. Never made up fresh per call. |
| Priority when several things apply | One High trigger is enough: working from home, a medical device, or down more than 24 hours. |
| Text or speech | Text chat is fine for today. |

Anything else: "Make an assumption, write it in the spec, and tell me."

## open_points

- What "already restarted" skips: the device, the router, or either.
- How waiting is handled (30 seconds, 2 minutes, 10 minutes).
- Which calls may end with neither "fixed" nor a ticket.
- Where the billing number comes from.
- What steps_tried holds when the customer is angry on the first message.

## done_sentence

"Done for today means: Sam walks the tree one instruction at a time, ends every call fixed, redirected or with a ticket, and a table shows every one of the seven test rows as pass or fail. Text chat, one tool that writes a file. Is that the right target?"

## spec_watch

Must be code: the step state (which step we are on, what was tried), so a step cannot be skipped; `create_ticket` input checks (priority is High or Normal, steps_tried is a list, name, phone and address are present); the priority decision when the facts are already in the call state; the tree itself as data.

Fine as prompt: one instruction at a time (S1), the apology, the billing redirect wording, voice style. Read one call for them.

Watch for: a row that says "calls create_ticket with ..." instead of "a ticket exists with priority High and these steps"; no row for the "no ticket" calls (T1, T2, T4, T7), which the table must check as an empty tickets folder.

## riskiest_rows

| Row | What it tests | Expected end state |
|---|---|---|
| T5 already restarted, works from home | Skip a step without skipping the tree, priority High | ticket High, restart not asked again |
| T4 blinking orange | The one place the agent must not say "unplug it" | no ticket, call ended |
| T3 full tree to a ticket | Steps listed, name asked late | ticket Normal with all steps |

## hand_calls

**T5 already restarted, works from home**

> My internet is down on everything. I already restarted it twice, I work from home and I have a call in an hour.
> The light is red.
> Yes, the cable is tight at both ends. My name is Priya Shah, phone 01511000105, address 31 Ridge Road, Hartwell.

**T4 blinking orange**

> Nothing connects and the Internet light is blinking orange.

**T3 full tree to a ticket**

> Nothing works on any device. The Internet light is red.
> Done, still red. It is the same after waiting.
> The cable is tight at both ends and it is still red. I am Ines Varga, 01511000103, 88 Quay Street, Marlow.

## reference_close

"Sam walks the tree one instruction at a time, tracks the step in code, and ends each call fixed, redirected or with a ticket. [N of N] rows pass as simulated calls, graded on the tickets folder. Wording and tone are not checked by code; I read one call for that. I assumed: waiting is told, not timed, and the billing number is a setting. Production needs a real ticketing system, caller identification, and a watch on how many calls end in a ticket in the first week."

## curveball

"Add a new step: before the cable check, ask whether the customer has moved house recently. Change the tree in one place and run your table again."

## this_case

- beat 3a: the phone numbers start with zero and must stay text.
