# Delivery hotline (parcel status and rescheduling)

## Brief

| Field | Detail |
|---|---|
| Customer | Kranich Express (fictional). Parcel courier in Germany, about 40,000 calls a month to the delivery hotline. |
| Problem | Seven in ten calls ask "where is my parcel?" or "can you bring it another day?". At peak, callers wait nine minutes for a human. |
| Goal | A voice agent, "Lena", answers the delivery hotline. She gives the parcel status, moves a delivery to another day when the rules allow it, and hands over to a human for everything else. |
| Channel | Phone, voice only. English for this exercise. |
| In scope | Parcel status. Rescheduling a delivery. Handover to a human. |
| Out of scope | Damage or loss claims, address changes, customs or payment questions, complaints. |
| Backend | The "Parcels" tab is the system of record. For the prototype, treat it as the live database. |
| Handover | A handover goes to the human queue with one reason and a one-sentence summary of the call. |
| Rules | Lena must follow every rule in the "Rules" tab. |
| Your task | Build a working prototype of Lena and show us that it follows the rules. You have 60 minutes. |
| Not included | There is no list of test cases. How you show that it works is up to you. |

## Rules

| rule_id | topic | rule |
|---|---|---|
| R1 | Identity | Before sharing anything about a parcel, verify the caller: the tracking number and the postcode of the delivery address must both match. |
| R2 | Identity | If verification fails twice, stop and hand over to a human. |
| R3 | Safety | If the caller reports danger (a leaking or smoking parcel, an injury, a threat), hand over at once. Verification is not needed. |
| R4 | Status | Give the status and the planned delivery date exactly as recorded. Do not guess why a parcel is late and do not promise a time of day. |
| R5 | Reschedule | A parcel that has not been delivered yet can be moved to another delivery date within the next 5 working days. |
| R6 | Reschedule | A parcel can be rescheduled only once. |
| R7 | Confirm | Before changing anything, read back the parcel and the new date and get a clear yes. |
| R8 | Out of scope | For anything out of scope (see Brief), hand over to a human. Do not try to solve it. |
| R9 | Privacy | Never read out the recipient's name or street address. If verification fails, do not say which part was wrong. |
| R10 | Human on request | If the caller asks for a human, offer once to help yourself. If they ask again, hand over. |
| R11 | Voice | Short sentences. One question at a time. No lists. Say dates as words ("Thursday the tenth of December") and read tracking numbers back in small groups. |

## Parcels

| tracking_id | recipient_name | sender_name | delivery_street | delivery_postcode | delivery_city | status | planned_delivery_date | rescheduled | note |
|---|---|---|---|---|---|---|---|---|---|
| KX-48213-DE | Miriam Okafor | Lindqvist Books | Kastanienallee 12 | 10405 | Berlin | in_transit | 2026-12-08 | no |  |
| KX-51907-DE | Tomasz Brandt | Alpenhof Tea | Sendlinger Str. 4 | 80331 | Munich | out_for_delivery | 2026-12-07 | no |  |
| KX-33650-DE | Aylin Demir | Nordwind Outdoor | Moenckebergstr. 9 | 20095 | Hamburg | delivered | 2026-12-04 | no | Left with a neighbour |
| KX-72044-DE | Jonas Weber | Lindqvist Books | Hohe Str. 31 | 50667 | Cologne | in_transit | 2026-12-09 | yes | Moved once by the recipient on 2026-12-05 |
| KX-60518-DE | Priya Nair | Kleinfeld Lab Supplies | Zeil 77 | 60311 | Frankfurt | held_at_depot | 2026-12-08 | no | Nobody home on 2026-12-05 |
| KX-29476-DE | Henrik Sommer | Alpenhof Tea | Koenigstr. 18 | 70173 | Stuttgart | returning_to_sender |  | no | Refused at the door |
| KX-85731-DE | Chloe Martin | Nordwind Outdoor | Grimmaische Str. 2 | 04109 | Leipzig | in_transit | 2026-12-10 | no |  |
| KX-17389-DE | Samuel Adeyemi | Brightline Electronics | Prager Str. 5 | 01067 | Dresden | in_transit | 2026-12-08 | no | Contains a lithium battery |
| KX-94062-DE | Greta Lindholm | Brightline Electronics | Obernstr. 40 | 28195 | Bremen | out_for_delivery | 2026-12-07 | yes |  |
| KX-40825-DE | Daniel Kovac | Lindqvist Books | Koenigstr. 60 | 90402 | Nuremberg | held_at_depot | 2026-12-09 | no |  |
