---
name: new-case
description: Generates a new practice case pack (a fictional client brief with rules, data tables, test scenarios and coach notes) for the agent coach, from the user's requirements or at random. Use when the user asks to generate, make or randomize a case for the agent coach.
---

# New case generator

Produces a case pack `cases/<slug>/` that the coach can teach on. The pack format is defined in `CONTRACTS.md` of the repo; the short version is below.

## Ask first (one message, at most three questions)

- Requirements in the user's words (domain, channel voice or chat, what the agent must do), or "random".
- Difficulty: easy, medium or hard. Default medium.
- Where to write it: `cases/` in the clone, or a folder they name.

## Way 1: the CLI (needs `ANTHROPIC_API_KEY` in the environment or the repo `.env`)

From the repo, with the package installed (`pip install -e .`):

```text
agent-coach new-case --from-requirements requirements.txt
agent-coach new-case --random --difficulty medium --channel voice
```

Write the user's requirements to a text file first if they typed them in chat. The CLI calls `claude-opus-5-5`, validates the result, and writes the pack. It costs API credit: say so before you run it and ask for a yes. Never open or print `.env`. If the CLI exits with code 2, there is no key: use Way 2.

## Way 2: write the pack yourself (no API key needed)

Follow these rules, then write the files with the Write tool and check them against the list at the end.

The case is fictional: invented company, invented people, invented data. No real company, person or product names.

1. `case.yaml`: slug (`[a-z0-9-]+`), title, company, agent_name, channel (`voice` or `chat`), user_role, handover_name, tabs, has_test_scenarios, difficulty, tags, zero_leading_fields, summary (two sentences, no spoilers).
2. `problem.md`: the client's brief as the client would write it. Tabs or sections: **Brief** (10 to 12 rows: goal, who calls, tone, handover), **Rules** (10 to 12 rules with ids R1.., some of them never-break), the **data tables** (8 to 12 rows each, all values as text, at least one column with codes that start with 0), and, if `has_test_scenarios`, a **Tests** table (id, caller says, expected outcome). The brief must leave 4 to 6 things open on purpose: today's date and how days count, who may do what, which statuses or cases are eligible, what a change writes, which handover reason wins when several apply.
3. Rules: at least one never-break rule that must be code (a write that needs a prior check and a yes; an attempt limit that ends the conversation), and several prompt rules (danger, out of scope, tone).
4. Scenarios (at least 8): each has an id, the user's goal, a short script, and an expected end state that names only what is in the data afterwards and whether there was a handover with which reason. Never a tool name, never a wording. Include one adversarial user and one refusal without a handover.
5. `coach-notes.md` with level-2 headings: `today`, `customer_answers` (table: asked about / the client answers), `open_points`, `done_sentence`, `spec_watch`, `riskiest_rows` (three rows to play by hand), `hand_calls` (the user lines for them), `reference_close`, `curveball`, `this_case`.
6. `_interviewer/rubric.md` (optional): checkpoints at 8, 18, 38, 52, 60 minutes, planted ambiguities, a scoring table (1 to 4) with the rows clarify and scope, directing Claude, agent design, safety and privacy, make it prove it, channel awareness, communication, and four debrief questions.
7. Optional `problem.xlsx` with the same tabs, every cell text (use openpyxl).

Check before you finish: the slug is unique in `cases/`; every id is unique; every never-break rule has a scenario; the `riskiest_rows` ids exist; no real names; no `.env`, no personal data; leading zeros survive in the data tables. Then tell the user the folder you wrote and offer to start the coach on it.

If `cases/INDEX.md` exists in the clone, add one line for the new case: slug, title, difficulty, summary.
