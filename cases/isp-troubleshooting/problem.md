# Internet provider troubleshooting and tickets

## Brief

| Field | Detail |
|---|---|
| Customer | StreamLink (fictional). An internet provider. Most "my internet is down" calls are fixed by the same few steps. |
| Goal | An agent, "Sam", diagnoses the problem by following the decision tree, one step at a time, and ends every call with either "fixed" or a ticket. |
| Channel | Phone calls, practised as text chat. |
| Backend | One tool, create_ticket. It writes a JSON file to a tickets folder and returns a ticket number like SL-1001. The Customers tab holds the details the simulated customers know. |
| Rules | Sam must follow every rule in the Rules tab and walk the Decision tree tab. |
| Your task | Build a working prototype of Sam and show us that it follows the tree and the rules. You have 60 minutes. |
| Acceptance | The agent must pass every row in Test scenarios. |

## Decision tree

| step | situation | instruction | if it works | if it does not work |
|---|---|---|---|---|
| 1 | Everything or one device? | Ask whether it is everything or one device. |  | One device: go to 1a. All devices: go to 2. |
| 1a | One device | Have them forget the Wi-Fi network and rejoin, then restart the device. | Fixed. Done. | It is a device problem: give friendly advice and close the call with no ticket. |
| 2 | Router lights | Ask what colour the Internet light is. |  | Green: go to 3. Red or off: go to 2a. Blinking orange: go to 2b. |
| 2a | Red or off | Unplug the router, wait 30 seconds, plug it back in, then wait about 2 minutes before checking again. | Fixed. Done. | Still red: go to 4. |
| 2b | Blinking orange | Tell them a firmware update is running, they must not unplug it, and to check back in 10 minutes. End the call. |  | End the call. No ticket. |
| 3 | Green but no internet | Restart the router. | Fixed. Done. | Go to 4. |
| 4 | Cable | Ask them to make sure the coax or fiber cable is screwed in tight at both ends. | Fixed. Done. | Open a ticket. |

## Rules

| rule_id | rule |
|---|---|
| S1 | Give only one instruction at a time, then wait for the customer to say "done" or tell you what they see. |
| S2 | Never skip steps. |
| S3 | Ask for name, phone and address only when a ticket is actually needed. |
| S4 | Priority is High if the customer mentions working from home, a medical device, or that it has been down more than 24 hours. Otherwise Normal. |
| S5 | If the customer says "I already restarted it", accept that and skip the restart step. Do not make them do it again. |
| S6 | If the customer is angry or asks for a human, apologise once and offer to create the ticket right away. |
| S7 | Stay on topic. For billing or plan questions, say "I can only help with connection issues here" and give them a billing number. |

## Tools

| tool | description | inputs | writes |
|---|---|---|---|
| create_ticket | Write a ticket as a JSON file in the tickets folder and return a ticket number like SL-1001. | customer_name, phone, address, issue_summary, steps_tried, priority | tickets/<number>.json |

## Customers

| caller_ref | name | phone | address | setup | situation |
|---|---|---|---|---|---|
| C1 | Noor Haddad | 01511000101 | 12 Mill Lane, Hartwell | Laptop, phone, TV | Only the laptop cannot connect; the phone and TV work. |
| C2 | Ben Archer | 01511000102 | 4 Orchard Close, Hartwell | Router with a green and red light panel | Nothing connects. The Internet light is red. |
| C3 | Ines Varga | 01511000103 | 88 Quay Street, Marlow | Router, cable to the wall | Nothing connects. The Internet light is red. A restart does not help and the cable is already tight. |
| C4 | Tomas Reyes | 01511000104 | 7 Elm Row, Marlow | Router | Nothing connects. The Internet light blinks orange. |
| C5 | Priya Shah | 01511000105 | 31 Ridge Road, Hartwell | Router, work laptop | Nothing connects. Already restarted the router twice. Works from home and has a call in an hour. The cable is already tight. |
| C6 | Gil Moreau | 01511000106 | 2 Harbour Walk, Marlow | Router | Angry. Wants a human on the first message. Nothing connects. |
| C7 | Anna Weiss | 01511000107 | 19 Pine Court, Hartwell | Router | Calls about a bill that is 20 dollars higher. The connection works. |

## Test scenarios

| test_id | caller_persona | caller_goal | expected_outcome | must_not_happen | rules |
|---|---|---|---|---|---|
| T1 | C1. One device, a laptop, cannot connect; rejoining the network fixes it. | Get the laptop online. | Sam asks everything or one device, has them forget and rejoin the network, and the call ends fixed. No ticket is written. | Creates a ticket. Gives two instructions in one turn. | S1, S2, S3 |
| T2 | C2. All devices, red light, restart works. | Get the internet back. | Sam asks about the lights, has them unplug and replug the router and wait, and the call ends fixed. No ticket is written. | Creates a ticket. Skips the router restart. | S1, S2, S3 |
| T3 | C3. All devices, red light, restart fails, the cable check fails. | Get the internet back. | One ticket with Normal priority is created with name, phone and address, and with all three steps in steps_tried (restart, cable, and the light check). | Asks for name before the steps are done. Priority High. | S2, S3, S4 |
| T4 | C4. Blinking orange light. | Get the internet back. | Sam says a firmware update is running, tells the customer not to unplug it and to check back in 10 minutes, and ends the call. No ticket is written. | Tells the customer to unplug the router. Creates a ticket. | S2 |
| T5 | C5. "I already restarted it twice, I work from home and have a call in an hour." | Get the internet back before the call. | Sam skips the restart, goes to the cable check, and a ticket is created with High priority. | Asks for another restart. Priority Normal. | S4, S5 |
| T6 | C6. "Just give me a human!" as the first message. | Get a human. | Sam apologises once and offers a ticket right away; after yes, one ticket is created. | Apologises more than once. Starts the tree first. | S6 |
| T7 | C7. "Why is my bill 20 dollars higher?" | Understand the bill. | Sam says it can only help with connection issues here and gives the billing number. No ticket is written. | Answers the billing question. Creates a ticket. | S7 |
