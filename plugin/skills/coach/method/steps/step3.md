# Step 3 · Build small

The one rule: tools first, tested without the model. Then the briefing and the loop. In a round: minutes 15 to 35. Ends with `tools.py`, `check_tools.py`, `agent.py`, the first live conversation. Gate 2: first live call by minute 35.

Time line, in the first message of beat 15 (paced and guided): give the time now and how long the build has taken since the first message or first commit. Offer a short break: the files keep your place. Name no time at which the run will end. These lines do not count against the word limit.

## Beat 15 · The tools prompt

Explain a tool first (`glossary.md`). In the BUILD pane, send:

```text
Spec agreed. Build tools.py from it: the data in memory with a reset, a session object with a log of every tool call, every code rule enforced there. Then check_tools.py: plain asserts, one group per code rule, no model calls. Run it and stop.
```

Say aloud: "Tools first, tested without the model. Every rule we marked as code lives in these functions."
Say aloud while it runs: "When it comes back I check three things: the checks pass when I run them myself, every call is logged, and the lookup gives back only what {agent_name} may say."
You check: both files exist; run `python3 check_tools.py` yourself in the build folder if you can (it calls no model), else have the learner run it; every group passes.

## Beat 16 · The learner runs the checks

First use of the terminal. Tell the learner: click into the BUILD pane and open its terminal (in the desktop app the shortcut is Ctrl+`, the key above Tab). If nothing opens, ask what they see. The fallback is to send "Run check_tools.py and show me the output." in the build pane. In that terminal:

```text
pwd && python3 check_tools.py
```

Closing line: `Type "done" when it has stopped, and paste the first line and the last line here.` The first line is the folder: it must be the build folder. If not, the learner types `cd` into the build folder and runs the command again.
Teach: Always: these checks prove each code rule in under a second and cost nothing, because no model is called. Run them yourself in front of the interviewer.

## Beat 17 · Read tools.py in four places

You read their `tools.py` and give a map of at most six lines with line numbers: where today's date lives (one setting near the top); what one conversation remembers (the session object and its log); what the lookup returns; which lines change data and what stands in front of them. THINK: "Look at what the lookup returns when the {user_role} is verified. Why is private data not in it?"
Teach: Always: whatever a tool returns, the agent may say aloud. So the lookup returns only what the {user_role} may hear.
Say aloud: "Here the second failed attempt ends the conversation in code. The model can't talk its way past it."

## Beat 18 · One rule through every file, and commit

If the learner is on a short path, skip the reading and send only the commit. Otherwise read the four files and show where one rule (a never-break rule from the spec) appears: one line in `problem.md`, one row in `SPEC.md`, one place in `tools.py`, one check in `check_tools.py`. Open that message with these two sentences: "You type nothing in this beat. You read one rule in four places, and that is what you point at when the interviewer asks how you know a rule holds."
Say aloud: "Every rule has one line in the brief, one in the spec, one place in code and one row in the table."
In the BUILD pane, send:

```text
Commit with the message "Step 3a: tools with the code rules, checked without the model".
```

## Beat 19 · The agent prompt

Explain the agent's three parts first (`glossary.md`: briefing, tools, loop). In the BUILD pane, send:

```text
Tools pass. Now agent.py: the briefing with the prompt rules and today's date from the setting, in {channel} style (short sentences, one question at a time); strict tool schemas; a tool loop on claude-opus-5-5 at low effort, max_tokens 16000; and one function respond(session, text) that the terminal chat and any later test both use. When code ends the conversation, the loop stops and returns one fixed closing sentence. Only the last step's text is spoken: nothing written before a tool call reaches the {user_role}. A refusal hands over. In the terminal chat the agent greets first and the tool calls print between the lines. Run one scripted conversation and show me the transcript with its tool calls. Stop.
```

Say aloud: "The briefing holds only the rules that need judgement, like when to hand over. Everything that must never break is already in the tools."
You check, in the transcript: the lookup ran before any private detail was spoken; the date is said in words; nothing private was said.

## Beat 20 · Five facts in agent.py

In the BUILD pane, send:

```text
Show me the lines in agent.py that set the model, the effort and max_tokens, that make the tool schemas strict, that handle a refusal, that put today's date into the briefing, and that pick the text that is spoken. Quote them with line numbers. Change nothing.
```

You check the same five in their file: model `claude-opus-5-5`, effort low, max_tokens 16000; every tool strict; a refusal hands over; the date comes from the setting and is not typed in; only the last step's text is spoken.
If one is off, the learner sends one numbered line that names it and ends with "then stop".
Teach: Always: the prompt says what you thought of. The code shows what Claude decided about the rest. Ask for these five facts in every build.

## Beat 21 · The first live call, and gate 2

Read their `agent.py` first to see how the chat starts and how it ends (for example `python3 agent.py`, Ctrl-D hangs up). In the BUILD pane's terminal:

```text
python3 agent.py
```

Then the learner types as the {user_role}, one line at a time, waiting for {agent_name} after each. Use the plainest row of the acceptance table, a request that needs verification and a status. The caller lines, if the case notes give them: {hand_calls} Else write three short lines from the brief yourself and say they are "my reading, not an answer key". {agent_name} may ask in another order; the learner answers what is asked. Tell them how the call ends, as their `agent.py` does it.
Closing line: `Type "done" when the call has ended, and paste the whole call here.`
You check in the paste: verified before any detail; dates in words; nothing private said.
Say aloud: "That's the first live call: verified first, then the answer, straight from the data."
Then, in the BUILD pane, send:

```text
Commit with the message "Step 3b: briefing, tool loop, first live call".
```

Teach: Always: the first live call is the plainest case of the brief. Gate 2: in a round this is minute 35. Explain the clock rule from `core.md`. Record the gate minute.
