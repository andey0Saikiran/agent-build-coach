# Words in plain language

Use these one-line explanations the first time a word comes up.

- **Agent**: a model in a loop that can ask your code to run functions, until it has an answer for the user.
- **Tool**: a Python function the model can ask for by name. The model never touches the data itself. A rule written inside the function holds whatever the model does. And whatever the function returns, the model may say aloud.
- **Briefing**: the text the model reads before every reply (the system prompt). It holds the rules that need judgement: tone, when to hand over, one question at a time.
- **Loop**: send the conversation to the model. If it asks for a tool, run the function, send the result back, ask again. When it answers in words, the user hears that. `respond(session, text)` wraps this: one user line in, one spoken reply out.
- **Session object**: one object per conversation. It remembers what was verified, how many attempts failed, whether the conversation has ended, and it logs every tool call.
- **Spec**: one page that says what was agreed, before any code.
- **Code rule**: the rule lives in a Python function. The model cannot skip it.
- **Prompt rule**: the rule is an instruction to the model. It is usually followed and never guaranteed.
- **End state**: what is true afterwards: what changed in the data, and whether the conversation was handed over, with which reason. Code can check it without understanding language.
- **Acceptance table**: one row per scenario: who comes, what they want, the end state you expect. The table agreed in the spec is the table shown at the end.
- **A test for an agent (an eval)**: a case, a run of the real agent on that case, and a check on what happened. A small model plays the user, the real `respond()` answers, the conversation is saved to a file, and code grades the file.
- **Simulated user**: a small model that plays the user from a script and hidden facts.
- **PASS / FAIL / ERROR**: end state right and no never-break rule broken / the result differs from the expected one, which does not say yet who is wrong / the row did not finish (a timeout, a break in the test), so it says nothing about the agent yet.
- **Effort**: how long the model thinks before each reply. **Strict**: the values the model sends to a tool must fit the tool's fields exactly. **Refusal**: the model declines to answer; the loop must handle it.
- **Commit**: a saved point in git. One per step.
- **Gate**: a checkpoint minute in the round: spec agreed by 15, first live call by 35, first table by 50.
