# CONTRACTS

Single source of truth for the interfaces between workstreams. Build against this file. If you need a change, ask the owner of the section; do not edit what you do not own.

Workstreams: **W1** contracts, method, plugin. **W2** case packs, `coachlib/cases.py`, generator. **W3** web UI, folder reader, CLI.

## 1. Repo layout and ownership

```
CONTRACTS.md  pyproject.toml  .gitignore  .env.example  CLAUDE.md            W1
.claude-plugin/marketplace.json                                              W1
plugin/.claude-plugin/plugin.json                                            W1
plugin/skills/coach/SKILL.md                                                 W1
plugin/skills/coach/method/                                                  W1
    core.md format.md glossary.md troubleshooting.md drill.md modes.md
    beats.yaml  steps/step0.md .. step6.md
    prompts/{learner-prompts,runtime-templates,traps}.md
    adapters/{claude-code,web}.md
plugin/skills/new-case/SKILL.md                                              W1
coachlib/__init__.py  method.py  format_lint.py  schemas.py                  W1
coachlib/cases.py  generator.py                                              W2
cases/<slug>/...   cases/INDEX.md                                            W2
coachlib/folder_reader.py  cli.py  web/ (app.py, coach.py, static/)          W3
tests/test_method.py test_format_lint.py                                     W1
tests/test_cases.py test_generator.py                                        W2
tests/test_folder_reader.py test_web.py                                      W3
README.md, docs/                                                             orchestrator
```

Rules for everyone: no `.env` is ever read or printed; no absolute home-directory paths and no personal data in any file; Python 3.10+; models in code: coach and agent `claude-opus-5-5`, simulated user `claude-haiku-5-5`, judge `claude-sonnet-5-5`; never pass `temperature` or `tool_choice`; `max_tokens=16000`; effort goes through `output_config={"effort": ...}` where one is set. Tests use fakes and make no API call.

Constants (in `coachlib/__init__.py`): `COACH_MODEL`, `AGENT_MODEL`, `USER_SIM_MODEL`, `JUDGE_MODEL`, `MAX_TOKENS`, `REPO_ROOT`, `METHOD_DIR`, `CASES_DIR`.

## 2. Case pack format

```
cases/<slug>/
  case.yaml            required
  problem.md           required  the client's brief as text, incl. the data tables
  problem.xlsx         optional  the same brief as a sheet (every cell text)
  coach-notes.md       optional  coach-only notes, see 2.2
  _interviewer/rubric.md  optional  hidden until the drill debrief, see 2.3
```

### 2.1 case.yaml

| field | type | meaning |
|---|---|---|
| slug | str | folder name, `[a-z0-9-]+` |
| title | str | short name of the case |
| company | str | fictional client company |
| agent_name | str | name of the agent persona |
| channel | str | `voice` or `chat` (voice is practised as text chat) |
| user_role | str | who talks to the agent: `caller`, `customer`, ... |
| handover_name | str | what a handover is called: `handover`, `transfer`, `escalation` |
| tabs | list[str] | tab or table names, in `problem.md` order |
| has_test_scenarios | bool | true when the brief brings its own test rows |
| difficulty | str | `easy`, `medium`, `hard` |
| tags | list[str] | free tags |
| zero_leading_fields | list[str] | columns whose values start with 0 and must stay text |
| summary | str | two sentences, no spoilers |

### 2.2 coach-notes.md

Level-2 headings `## <slot>`; the body is free markdown. Known slots: `today`, `customer_answers` (table: asked about / the client answers), `open_points` (what the brief leaves open on purpose), `done_sentence`, `spec_watch` (what to look for in the learner's spec: rules that must be code, rows that name a tool), `riskiest_rows` (three rows to play by hand, with caller lines), `hand_calls` (the caller lines for them), `reference_close`, `curveball` (one line, used in the drill), `this_case` (lines `- beat <id>: text`). A pack without coach-notes is valid: the coach derives these from `problem.md`, tells the learner so, and labels them "my reading, not an answer key". Coach-notes are for the coach and are never shown to the learner as a file.

### 2.3 rubric.md

Hidden. Checkpoints, planted ambiguities, scoring table (1 to 4 per area), debrief questions. The interviewer answers and the curveball live in coach-notes, so the drill works without the rubric until the debrief. `build_system_prompt` includes the rubric only when `mode == "drill"` and `phase == "debrief"`.

### 2.4 Bundled cases and the plugin cache

Plugin files are copied to a cache, so the skill reads only files under `plugin/`. Cases live at `cases/` in the repo, outside `plugin/`. Limitation, documented in the skill: when run from a clone, the coach reads `cases/INDEX.md` (W2 writes it, one line per case: slug, title, difficulty, summary) and `cases/<slug>/`. When installed as a plugin without the clone, only "generate a case" and "bring your own brief" are offered; the new-case skill can generate a pack into any folder the learner chooses. Do not duplicate cases into `plugin/`.

## 3. Python API

### 3.1 `coachlib/schemas.py` (Pydantic v2)

- `CaseMeta`: the table in 2.1. `CasePack` (dataclass-like model): `meta: CaseMeta`, `root: Path`, `problem_md: str`, `problem_xlsx: Path | None`, `coach_notes: str | None`, `rubric: str | None`.
- `Beat`: `id: str` (`"1"`, `"3a"`, `"10b"`), `step: int` 0..6, `title: str`, `kind: Literal["prompt","think","check","say","teach"]`, `closing: Literal["done","done_paste","question","next"]`, `optional: bool=False`, `slots: list[str]=[]`, `max_blocks: int=1`, `extended: bool=False` (word cap 170).
- Generator model `CaseSpec`: `slug, title, company, agent_name, channel, user_role, handover_name, difficulty, tags, summary, goal, today (optional)`, `rules: list[Rule]`, `tools: list[Tool]`, `entities: list[Entity]`, `ambiguities: list[Ambiguity]`, `scenarios: list[Scenario]`, `riskiest: list[str]` (three scenario ids), `reference_close: str|None`, `rubric: str|None`.
  - `Rule{id, text, kind: "code"|"prompt", never_break: bool}`
  - `Tool{name, description, inputs: list[str], writes: str|None}`
  - `Entity{name, columns: list[str], rows: list[list[str]]}` (all cells text)
  - `Ambiguity{question, answer}`
  - `Scenario{id, user_goal, script: list[str], expected_end_state: str}`
  - Validation: unique ids; at least one `code` rule and one `never_break` rule; at least 3 ambiguities and 6 scenarios; `riskiest` ids exist; an expected end state names data and handover, never a tool or wording (soft check, warning list via `CaseSpec.warnings()`).
  - `CaseSpec.zero_leading_fields()` returns columns whose values start with `0` and are digits; `CaseSpec.to_meta()` returns `CaseMeta`.

### 3.2 `coachlib/method.py`

```python
load_method() -> Method                    # parsed beats + file texts, cached
list_beats() -> list[Beat]                 # beats.yaml order, validated
beat(id: str) -> Beat
step_text(step: int) -> str                # whole stepN.md
beat_text(id: str) -> str                  # the "## Beat <id> ·" section only
slots_for(beat_id) -> list[str]
slot_source(name) -> "meta" | "notes" | "runtime"
resolve_slots(case, beat_id=None) -> dict[str, str | None]   # None = coach derives
notes_sections(coach_notes: str | None) -> dict[str, str]
build_system_prompt(case, mode="guided", adapter="claude-code", beat_id="1", phase="run") -> str
```

`case` is a slug, a `CaseMeta` or a `CasePack`. `mode` in `guided|paced|drill`; `adapter` in `claude-code|web`; `phase` in `run|debrief` (only matters for drill). Output order: core, format, glossary, troubleshooting, mode block, adapter, the current step file, drill.md (drill only), the case pack (meta, problem.md, coach-notes), the rubric (drill + debrief only). The text never contains anything from `_interviewer/` otherwise. Pack lookup: `coachlib.cases.load_case` if it imports, else a built-in reader of `cases/<slug>/`.

### 3.3 `coachlib/format_lint.py`

`lint(text, mode, *, beat_id=None, kind=None, closing=None, max_blocks=None) -> list[str]` returns violations, empty when fine. Checks: position line by mode, word cap (120; 130 for `check` and `teach`; 170 for the extended messages), at most three check or cross lines, closing line in the allowed set, no praise words, at most `max_blocks` code blocks (default 1). In drill, the hour has no position line and no closing line (`Interviewer:` lines).

Position line: guided `Step 2 of 6 · Spec · beat 12 of 37`; paced adds ` · 12 min · gate 1 at 15` (after the third gate ` · 52 min · gates done`); a first message starts with `Start`, the plan reply with `Plan`; drill uses `Start`, `Run 2 · setup`, `Run 2 · debrief`.

### 3.4 `coachlib/cases.py` (W2)

```python
list_cases() -> list[CaseMeta]          # sorted by slug
load_case(slug: str) -> CasePack        # raises KeyError if missing; never reads outside cases/<slug>
case_path(slug) -> Path
save_case(spec: CaseSpec, out_dir=CASES_DIR, overwrite=False) -> Path   # writes the pack incl. coach-notes
```

### 3.5 `coachlib/folder_reader.py` (W3)

```python
class BuildFolder:
    def __init__(self, path: str | Path): ...
    def list(self) -> list[str]          # relative paths, no .git, no __pycache__, no .env
    def read(self, rel: str) -> str      # refuses .env*, paths outside the folder, binary; caps size; applies redact()
    def git_log(self) -> str             # git log --oneline --format with date
    def git_status(self) -> str          # git status --short
    def git_diff(self, ref: str | None = None) -> str   # read only
def redact(text: str) -> str            # masks API-key-like strings (sk-ant-..., long tokens)
```

Read-only. It never runs python or anything that costs API credit.

### 3.6 Generator CLI (W2 logic, W3 wires `agent-coach new-case`)

```
agent-coach new-case --from-requirements FILE|-  [--slug S] [--out DIR] [--overwrite]
agent-coach new-case --random [--seed N] [--difficulty easy|medium|hard] [--channel voice|chat] [--out DIR]
agent-coach cases                      # prints slug, title, difficulty
agent-coach web [--host 127.0.0.1] [--port 8765] [--no-open]
```

Entry point `coachlib.cli:main` (console script `agent-coach` in `pyproject.toml`). The generator calls `claude-opus-5-5` with a `CaseSpec` JSON schema, validates, then `save_case`. Without an API key it exits with code 2 and prints the hint to use the `new-case` plugin skill.

### 3.7 Web endpoints (W3)

```
GET  /api/health
GET  /api/cases                 -> [CaseMeta]
GET  /api/cases/{slug}          -> CaseMeta + problem_md (never coach-notes, never rubric)
POST /api/cases/generate        {requirements?: str, random?: bool, seed?, difficulty?, channel?} -> CaseSpec preview
POST /api/cases                 {spec: CaseSpec} -> CaseMeta (saves the pack)
POST /api/sessions              {case_slug, mode, build_folder} -> {id, state}
GET  /api/sessions/{id}         -> state {beat_id, mode, started_at, elapsed_min, gate_minutes, phase}
POST /api/sessions/{id}/message {text} -> text/event-stream (coach tokens, tool events, state)
POST /api/sessions/{id}/clock   {action: "start"|"gate"}   # paced and drill
GET  /
```

The key comes from the process environment or the repo-root `.env` loaded by `python-dotenv` in code. It is never sent to the browser, never logged, never stored.

## 4. beats.yaml

`plugin/skills/coach/method/beats.yaml`: `beats:` list of mappings with the `Beat` fields. 37 numbered beats; `3a`, `3b`, `10a`, `10b`, `28a`, `28b` are lettered. Each beat has a `## Beat <id> · <title>` section in `steps/step<step>.md`; `load_method` fails loudly if one is missing or extra.

Kinds: `prompt` sends one prompt to the build session; `think` asks the learner before telling; `check` reads the build and reports; `say` gives a line to say aloud; `teach` explains.
Closings: `done` -> `Type "done" when Claude has stopped.`; `done_paste` -> `Type "done" when it has stopped, and paste the last lines here.`; `question` -> the question is the last line; `next` -> `Say "next" when you are ready.`

### Slots

`{name}` braces in step files are case-pack slots. `[square brackets]` are filled by the coach from the learner's build.
- meta (from case.yaml, always resolvable): `agent_name company channel user_role handover_name tabs title summary zero_leading_fields case_path`
- notes (from coach-notes sections; None means derive and label "my reading, not an answer key"): `today customer_answers open_points done_sentence spec_watch riskiest_rows hand_calls reference_close curveball this_case`
- runtime (from the session, never the case): `build_folder elapsed_min gate_minutes`

## 5. Coach tools

- Claude Code adapter: Read, `git -C <folder>`, and the desktop-app session tools when present (optional). Never run what calls the API.
- Web adapter, read only: `list_build()`, `read_file(path)`, `git_log()`, `git_status()`, `git_diff(ref?)`, `advance_beat(beat_id, gate_minute?)`. Backed by `BuildFolder`. The coach never claims a check it did not read.
