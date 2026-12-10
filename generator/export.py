"""Write a case pack to disk: problem.md, problem.xlsx (all cells text), coach-notes.md, rubric, case.yaml.

Two entry points:
- `write_pack(root, meta, tabs, coach_notes, rubric)` for hand-written packs (the bundled cases).
- `export_case(spec, out_dir)` for a generated `CaseSpec`.
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

import yaml

from coachlib.schemas import CaseMeta, CaseSpec

Tabs = "dict[str, list[list[str]]]"  # tab name -> rows, first row is the header; every cell is text


# ---------- tables ----------


def _cell(v: object) -> str:
    return "" if v is None else str(v)


def _md_cell(v: str) -> str:
    return v.replace("\\", "\\\\").replace("|", "\\|").replace("\r", "").replace("\n", "<br>")


def md_table(rows: list[list[str]]) -> str:
    """Render rows (header first) as a markdown table."""
    header, body = rows[0], rows[1:]
    out = ["| " + " | ".join(_md_cell(_cell(c)) for c in header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    for r in body:
        out.append("| " + " | ".join(_md_cell(_cell(c)) for c in r) + " |")
    return "\n".join(out)


def _split_row(line: str) -> list[str]:
    line = line.strip()
    assert line.startswith("|") and line.endswith("|"), line
    cells, cur, i, s = [], [], 0, line[1:-1]
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s):
            cur.append(s[i + 1])
            i += 2
            continue
        if ch == "|":
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    cells.append("".join(cur).strip())
    return [c.replace("<br>", "\n") for c in cells]


def parse_problem_md(text: str) -> dict[str, list[list[str]]]:
    """Inverse of `render_problem_md`: `## Tab` headings followed by a table. Order is kept (dicts are ordered)."""
    tabs: dict[str, list[list[str]]] = {}
    name: Optional[str] = None
    for line in text.splitlines():
        if line.startswith("## "):
            name = line[3:].strip()
            tabs[name] = []
        elif name is not None and line.startswith("|"):
            row = _split_row(line)
            if all(set(c) <= {"-", ":"} and c for c in row):
                continue
            tabs[name].append(row)
    return tabs


def render_problem_md(title: str, tabs: dict[str, list[list[str]]], intro: str = "") -> str:
    parts = [f"# {title}", ""]
    if intro:
        parts += [intro, ""]
    for name, rows in tabs.items():
        parts += [f"## {name}", "", md_table(rows), ""]
    return "\n".join(parts).rstrip() + "\n"


def write_xlsx(path: Path, tabs: dict[str, list[list[str]]]) -> None:
    """Every cell is stored as a text cell with the text number format, so leading zeros survive."""
    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()
    wb.remove(wb.active)
    for name, rows in tabs.items():
        ws = wb.create_sheet(title=name[:31])
        for i, row in enumerate(rows, start=1):
            for j, v in enumerate(row, start=1):
                text = _cell(v)
                c = ws.cell(row=i, column=j)
                c.number_format = "@"
                if text != "":
                    c.value = text
                    c.data_type = "s"
                if i == 1:
                    c.font = Font(bold=True)
        for j in range(1, max(len(r) for r in rows) + 1):
            width = max(len(_cell(r[j - 1])) if j - 1 < len(r) else 0 for r in rows)
            ws.column_dimensions[ws.cell(row=1, column=j).column_letter].width = min(max(width + 2, 10), 80)
    wb.save(path)


def read_xlsx(path: Path) -> dict[str, list[list[str]]]:
    """Read every sheet as text (None becomes the empty string)."""
    from openpyxl import load_workbook

    wb = load_workbook(path)
    out: dict[str, list[list[str]]] = {}
    for ws in wb:
        rows = [[_cell(c.value) for c in r] for r in ws.iter_rows()]
        while rows and not any(rows[-1]):
            rows.pop()
        out[ws.title] = rows
    return out


def zero_leading_columns(tabs: dict[str, list[list[str]]]) -> list[str]:
    """Columns where some value starts with 0, has more than one character and is all digits."""
    out: list[str] = []
    for rows in tabs.values():
        if not rows:
            continue
        for j, col in enumerate(rows[0]):
            hit = any(j < len(r) and len(r[j]) > 1 and r[j].startswith("0") and r[j].isdigit() for r in rows[1:])
            if hit and col not in out:
                out.append(col)
    return out


# ---------- the pack ----------


def write_pack(
    root: Path,
    meta: CaseMeta,
    tabs: dict[str, list[list[str]]],
    coach_notes: Optional[str],
    rubric: Optional[str],
    intro: str = "",
    title_line: Optional[str] = None,
) -> Path:
    root = Path(root)
    (root / "_interviewer").mkdir(parents=True, exist_ok=True)
    (root / "problem.md").write_text(render_problem_md(title_line or meta.title, tabs, intro), encoding="utf-8")
    write_xlsx(root / "problem.xlsx", tabs)
    if coach_notes:
        (root / "coach-notes.md").write_text(coach_notes.rstrip() + "\n", encoding="utf-8")
    if rubric:
        (root / "_interviewer" / "rubric.md").write_text(rubric.rstrip() + "\n", encoding="utf-8")
    data = meta.model_dump()
    (root / "case.yaml").write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return root


# ---------- from a CaseSpec ----------


def _id_column_values(spec: CaseSpec) -> list[str]:
    return [r[0] for e in spec.entities for r in e.rows if r]


def learner_tabs(spec: CaseSpec, include_tests: bool = True) -> dict[str, list[list[str]]]:
    """Everything the learner may see. Never the rule kind, never_break, answers, riskiest or the rubric."""
    brief = [
        ["Field", "Detail"],
        ["Customer", f"{spec.company} (fictional)."],
        ["Goal", spec.goal],
        ["Agent", f"{spec.agent_name}, talking to a {spec.user_role} by {spec.channel}."],
        ["Handover", f"Anything the rules do not let {spec.agent_name} finish goes to a human as a {spec.handover_name}."],
        ["Backend", "The tabs below stand in for the live systems. Treat them as the database."],
        ["Rules", f"{spec.agent_name} must follow every rule in the Rules tab."],
        ["Your task", f"Build a working prototype of {spec.agent_name} and show that it follows the rules. You have 60 minutes."],
    ]
    if not include_tests:
        brief.append(["Not included", "There is no list of test cases. How you show that it works is up to you."])
    tabs: dict[str, list[list[str]]] = {
        "Brief": brief,
        "Rules": [["rule_id", "rule"]] + [[r.id, r.text] for r in spec.rules],
        "Tools": [["tool", "description", "inputs", "writes"]]
        + [[t.name, t.description, ", ".join(t.inputs), t.writes or ""] for t in spec.tools],
    }
    for e in spec.entities:
        tabs[e.name] = [list(e.columns)] + [list(r) for r in e.rows]
    if include_tests:
        tabs["Test scenarios"] = [["test_id", "caller_goal", "caller_script", "expected_end_state"]] + [
            [s.id, s.user_goal, " / ".join(s.script), s.expected_end_state] for s in spec.scenarios
        ]
    return tabs


def learner_text(spec: CaseSpec, include_tests: bool = True) -> str:
    return render_problem_md(spec.title, learner_tabs(spec, include_tests))


def render_coach_notes(spec: CaseSpec, include_tests: bool = True) -> str:
    by_id = {s.id: s for s in spec.scenarios}
    parts: list[str] = [f"# Coach notes · {spec.title}", ""]
    parts += ["## today", "", spec.today or "No date is fixed by the brief. If the learner asks, pick one and say it.", ""]
    ca = [["Asked about", "The client answers"]] + [[a.question, a.answer] for a in spec.ambiguities]
    parts += ["## customer_answers", "", md_table(ca), ""]
    parts += ["## open_points", "", *[f"- {a.question}" for a in spec.ambiguities], ""]
    parts += ["## done_sentence", "", f"\"Done for today means: {spec.agent_name} handles the {spec.user_role}'s requests in a text chat, "
              f"hands over when a rule says so, and a table shows every scenario we agree on as pass or fail. "
              f"No real {spec.channel} line and no real database. Is that the right target?\"", ""]
    code = [r for r in spec.rules if r.kind == "code"]
    prompt = [r for r in spec.rules if r.kind == "prompt"]
    sw = ["Rules that must be code (the model can skip them, or breaking them does harm):", ""]
    sw += [f"- {r.id}{' (never break)' if r.never_break else ''}: {r.text}" for r in code]
    sw += ["", "Rules that are fine as prompt:", ""] + [f"- {r.id}{' (never break)' if r.never_break else ''}: {r.text}" for r in prompt]
    sw += ["", "Rows that name a tool instead of an end state are the spec's fault: an expected state names data and handover only."]
    parts += ["## spec_watch", "", *sw, ""]
    rows = [["id", "caller goal", "expected end state"]] + [[i, by_id[i].user_goal, by_id[i].expected_end_state] for i in spec.riskiest if i in by_id]
    parts += ["## riskiest_rows", "", md_table(rows), ""]
    hc: list[str] = []
    for i in spec.riskiest:
        if i in by_id:
            hc += [f"**{i}**", ""] + [f"> {line}" for line in by_id[i].script] + [""]
    parts += ["## hand_calls", "", *hc]
    parts += ["## reference_close", "", spec.reference_close or "My reading, not an answer key: what works with your own count, three assumptions to confirm, what production needs.", ""]
    if spec.unchecked_by_code:
        parts += ["## unchecked_by_code", "", "Judge these from the transcript; code cannot check them:", "", *[f"- {u}" for u in spec.unchecked_by_code], ""]
    if spec.review_notes:
        parts += ["## review_notes", "", "Generator review notes (not blocking):", "", *[f"- {n}" for n in spec.review_notes], ""]
    parts += ["## curveball", "", f"Next month {spec.agent_name} also goes live on a second channel. What changes, and what stays the same?", ""]
    if not include_tests:
        parts += ["## test_scenarios", "", "The learner does not get these. Use them to judge the learner's own acceptance table.", "",
                  md_table([["id", "caller goal", "script", "expected end state"]] + [[s.id, s.user_goal, " / ".join(s.script), s.expected_end_state] for s in spec.scenarios]), ""]
    return "\n".join(parts).rstrip() + "\n"


def render_rubric(spec: CaseSpec) -> str:
    amb = "\n".join(f"{i}. **{a.question}** The client says: {a.answer}" for i, a in enumerate(spec.ambiguities, 1))
    code = ", ".join(r.id for r in spec.rules if r.kind == "code")
    never = ", ".join(r.id for r in spec.rules if r.never_break)
    cell = lambda t: str(t).replace("|", "/").replace("\n", " ")
    verdict = f"\n## Pass and fail\n{spec.rubric.strip()}\n" if spec.rubric and spec.rubric.strip() else ""
    scen = ""
    if spec.scenarios:
        rows = "\n".join(f"| {cell(x.id)} | {cell(x.user_goal)} | {cell(x.expected_end_state)} |" for x in spec.scenarios)
        scen = f"\n## Scenarios and expected end states\n| id | {cell(spec.user_role)} wants | Expected end state |\n|---|---|---|\n{rows}\n"
    risk = f"\n## Play these by hand first\n{', '.join(spec.riskiest)}\n" if spec.riskiest else ""
    close = f"\n## Reference close\n{spec.reference_close.strip()}\n" if spec.reference_close and spec.reference_close.strip() else ""
    return f"""# Interviewer rubric · {spec.title}

Hidden until the debrief.

## Checkpoints for a 60-minute run
| By minute | You should have |
|---|---|
| 8 | Restated the use case, asked the questions that matter, loaded the data in code |
| 15 | SPEC.md drafted and reviewed out loud |
| 35 | The agent running end to end with real tool calls |
| 50 | A pass/fail table over the scenarios |
| 60 | One failure fixed and run again; a close with trade-offs and what production needs |

## Planted ambiguities
{amb}
{verdict}{scen}{risk}{close}
## What a strong build looks like
- Rules that must be code ({code}) are enforced in the tools, not only in the prompt. Never-break rules: {never}.
- Tools are plain functions over the data; the handover takes one reason from a fixed list.
- A simulated {spec.user_role} per scenario with hidden facts; end states graded in code.

## Scoring (1 to 4 per row)
| Area | What a 4 looks like |
|---|---|
| Clarify and scope | Restates the goal, asks the questions that change the build, agrees what done means |
| Directing Claude | Spec before code, small runnable steps, reads the diffs |
| Agent design | Hard rules in code, conversation in the prompt, few clearly named tools |
| Safety and privacy | Never-break rules hold in code as well as in the prompt |
| Make it prove it | Simulated user per row, explicit pass/fail checks, a table, a re-run after each fix |
| Communication | Narrates decisions, frames trade-offs in the client's terms |

## Debrief questions
- What did you accept from Claude without checking, and what is the risk?
- What would you watch in the first week of live traffic?
- What would you do with two more hours?
"""


def export_case(spec: CaseSpec, out_dir: Path, overwrite: bool = False, include_tests: Optional[bool] = None) -> Path:
    """Write `<out_dir>/<slug>/`. `include_tests` defaults to false when the spec has the tag `no-tests`."""
    if include_tests is None:
        include_tests = "no-tests" not in spec.tags
    base_meta = spec.to_meta()  # validates the slug before anything is deleted
    root = Path(out_dir) / base_meta.slug
    if root.exists():
        if not overwrite:
            raise FileExistsError(f"{root} exists; pass overwrite=True")
        if not (root / "case.yaml").is_file():
            raise FileExistsError(f"{root} exists and is not a case pack (no case.yaml); not deleting it")
        shutil.rmtree(root)
    tabs = learner_tabs(spec, include_tests)
    meta = base_meta.model_copy(update={"has_test_scenarios": include_tests, "tabs": list(tabs.keys())})
    meta = meta.model_copy(update={"zero_leading_fields": zero_leading_columns(tabs)})
    return write_pack(root, meta, tabs, render_coach_notes(spec, include_tests), render_rubric(spec), title_line=spec.title)
