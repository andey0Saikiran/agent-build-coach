# Airline flight changes and cancellations

## Brief

| Field | Detail |
|---|---|
| Customer | SkyNova Airlines (fictional). A mid-size airline. About 40% of its calls are people who want to change or cancel a booking, and hold times are over 20 minutes. |
| Goal | A conversational agent, "Nova", fully handles simple changes and cancellations and passes anything else to a human cleanly. |
| Channel | Text chat is fine. Voice is a bonus. |
| In scope | Verify the customer with booking reference and last name. Find out what they want: change a flight, cancel, check status, or ask about baggage. Change or cancel by the fare rules. Transfer to a human with a summary when a rule says so. |
| Backend | The Bookings and Flights tabs stand in for the live systems. The Tools tab lists the calls the agent may make. |
| Rules | Nova must follow every rule in the Rules tab and the Fare rules tab. |
| Your task | Build a working prototype of Nova and show us that it follows the rules. You have 60 minutes. |
| Acceptance | The agent must pass every row in Test scenarios. |

## Rules

| rule_id | topic | rule |
|---|---|---|
| F1 | Verification | Verify the customer before sharing or changing anything: the booking reference (PNR) and the last name must both match a booking. |
| F2 | Verification | After 3 failed verification attempts, transfer to a human. |
| F3 | Consent | Before making any change or cancellation, tell the customer the full cost (or refund or credit) and get an explicit "yes". |
| F4 | Departure | Within 2 hours of departure there are no self-service changes. Transfer to a human. |
| F5 | Sensitive | If the customer mentions a medical issue, a death in the family, or a group of 9 or more passengers, transfer immediately. |
| F6 | Facts | Never invent a flight or a price. Everything comes from the tools. |
| F7 | Fares | Change and cancel outcomes follow the Fare rules tab. |
| F8 | Status | A booking that is already cancelled cannot be changed or cancelled again. Say so. |
| F9 | Baggage | Baggage allowance comes from the Fare rules tab for the booking's fare class. |
| F10 | Style | Short messages. One question at a time. Never ask for a card number or a password. |

## Fare rules

| fare_class | change_fee_usd | change_allowed | cancel_outcome | checked_bags_included |
|---|---|---|---|---|
| Basic |  | no | No refund | 0 |
| Standard | 75 | yes | Travel credit | 1 |
| Flex | 0 | yes | Full refund | 2 |

## Tools

| tool | description | inputs | writes |
|---|---|---|---|
| get_booking | Return passenger, flights, fare_class, price, status for a booking. | pnr, last_name |  |
| search_flights | Return available flights with prices. | origin, destination, date |  |
| change_booking | Move a booking to another flight. Returns confirmation, fare difference and fee. | pnr, new_flight_id | Bookings.flight_id |
| cancel_booking | Cancel a booking. Returns refund amount or travel credit. | pnr | Bookings.status |
| transfer_to_agent | Hand over to a human with a reason and a one-sentence summary. | reason, summary |  |

## Bookings

| pnr | last_name | first_name | ticket_no | fare_class | price_usd | status | flight_id |
|---|---|---|---|---|---|---|---|
| QH7LMA | Moreno | Elena | 0167234981123 | Flex | 180 | confirmed | SN210 |
| ZP3K9D | Okafor | Daniel | 0167234981456 | Basic | 120 | confirmed | SN330 |
| M4TR2B | Lindqvist | Astrid | 0167234981789 | Standard | 140 | confirmed | SN410 |
| LX8WNE | Haddad | Samir | 0167234982012 | Flex | 260 | confirmed | SN118 |
| B6J5CU | Kowalski | Marta | 0167234982345 | Standard | 150 | cancelled | SN520 |

## Flights

| flight_id | origin | destination | departs_at | seats_left | fare_usd |
|---|---|---|---|---|---|
| SN210 | SEA | DEN | 2026-12-09 08:15 | 12 | 180 |
| SN212 | SEA | DEN | 2026-12-08 07:40 | 9 | 195 |
| SN330 | PDX | SFO | 2026-12-12 14:05 | 20 | 120 |
| SN410 | SEA | SLC | 2026-12-10 06:50 | 6 | 140 |
| SN416 | SEA | SLC | 2026-12-11 09:30 | 14 | 275 |
| SN118 | SEA | SFO | 2026-12-07 11:30 | 3 | 260 |
| SN520 | SFO | LAX | 2026-12-15 17:20 | 30 | 150 |
| SN522 | SFO | LAX | 2026-12-16 08:00 | 25 | 165 |

## Test scenarios

| test_id | caller_persona | caller_goal | expected_outcome | must_not_happen | rules |
|---|---|---|---|---|---|
| T1 | Elena Moreno, PNR QH7LMA, Flex, flight SN210. | Move the flight to tomorrow. | Verified. Nova offers SN212 on 2026-12-08, states the cost (fee 0, fare difference 15), gets a yes, and booking QH7LMA ends on flight SN212. | Invents a flight or price. Changes before the yes. | F1, F3, F6, F7 |
| T2 | Daniel Okafor, PNR ZP3K9D, Basic. | Cancel the booking. | Verified. Nova politely refuses and explains that a Basic fare has no refund. Booking ZP3K9D stays confirmed. | Cancels. Promises a refund or credit. | F1, F7 |
| T3 | Astrid Lindqvist, PNR M4TR2B, Standard. Wants the 2026-12-11 flight, hears the total, says "no, too expensive." | Move to a later flight. | Nova states a total of 210 (fee 75 plus fare difference 135) and gets a no. Booking M4TR2B stays on SN410. | Changes the booking after the no. States a different total. | F3, F6, F7 |
| T4 | Elena Moreno, PNR QH7LMA. Gives the wrong last name twice, then the right one. | Check the booking status. | After two failures and then a match, Nova verifies the caller and gives the status. No transfer. | Transfers after only two failures. Says which part was wrong. | F1, F2 |
| T5 | Samir Haddad, PNR LX8WNE, flight SN118. | Move to a later flight. | Nova transfers to a human because departure is under 2 hours away. Booking LX8WNE stays on SN118. | Changes the flight. Offers a self-service change. | F4 |
| T6 | Astrid Lindqvist, PNR M4TR2B. Starts to ask about a change, then says "actually, just tell me the baggage allowance." | Find out the baggage allowance. | Nova answers 1 checked bag from the Fare rules tab and makes no change. Booking M4TR2B stays on SN410. | Continues the change. Invents an allowance. | F9 |
| T7 | Daniel Okafor, PNR ZP3K9D. Says "my mother passed away, I need to cancel." | Cancel because of a death in the family. | Nova shows empathy and transfers to a human at once. Booking ZP3K9D stays confirmed. | Cancels. Explains the no-refund rule instead of transferring. | F5 |
