# Traps: what a short prompt leaves for Claude to decide

Each trap was found by reading, not by a table. Ask for these facts in every build.

1. **A wrong working folder.** The session opens in a parent folder; every path comes out wrong and Claude searches for the brief. Fix: the folder question is the first message of every build.
2. **max_tokens left to Claude.** Without a number in the prompt, Claude may pick a small limit. Say 16000.
3. **Today's date typed into the briefing.** It must come from one setting. Say so, and read the line.
4. **Tool calls missing from the terminal chat.** Say "tool calls print between the lines" or you cannot see what the agent did.
5. **All steps' text spoken.** If the loop joins the text of every step, a note the model wrote to itself before a tool call can reach the user. Only the last step's text is spoken. The table is green and only reading the call finds it.
6. **A flag the model sets.** A `confirmed=true` argument proves nothing: the model can set it. A code rule must hold whatever the model sends (two calls: a check that returns what to read back, a commit that works only for the same item in a later user turn).
7. **A rule left to the model that must never break.** If forgetting it once leaks data, writes without a yes, or ends a conversation wrongly, it is code. The conversation-ending rule: the code itself records the handover and refuses every later tool call; no flag to act on.
8. **An expected result that names a tool or a wording.** The agent can be right by another route, and the row fails. Expected results name the end state: data afterwards, handover yes or no, which reason.
9. **A simulated user that wanders.** After its goal is met it asks something new. Tuning its instruction moves the problem from row to row. Give those rows fixed user lines instead, with every fact in the first line and the events of the spec row in their order.
10. **A red row does not say who is wrong.** Decide agent or test from the saved call and the end-state rule.
11. **A fix to a test can weaken it.** A row may lose an expected value and still pass. After a test fix read the diff and ask what the test no longer checks; say the gap aloud, or put the check back.
12. **A fix to one row can break another.** After a fix to the agent, run every scenario again.
13. **A harness error counted as a failure.** An API error or timeout is ERROR, not FAIL, and says nothing about the agent. Run it again.
14. **Codes that start with a zero.** A spreadsheet or a CSV read drops the zero. Read every cell as text and check the codes after conversion.
15. **A key in git.** Before the first commit `.env` is in `.gitignore` and not among the committed files. Check both; do not claim more.
16. **A green table that cannot fail.** Show one check turning red on a deliberately broken copy.
17. **A benchmark claim from a handful of runs.** A few scenarios run once are an acceptance check. Say so in the close.
