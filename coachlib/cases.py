"""Case packs on disk: list, load, save. See CONTRACTS.md sections 2 and 3.4.

The hidden rubric is never part of a normal `load_case`. Ask for it with `load_rubric(slug)` or
`load_case(slug, include_rubric=True)`, and only after the drill hour is over.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional, Union

import yaml

from . import CASES_DIR
from .schemas import SLUG_RE, CaseMeta, CasePack, CaseSpec

_DIFF_ORDER = {"easy": 0, "medium": 1, "hard": 2}


def _check_slug(slug: str) -> str:
    if not isinstance(slug, str) or not SLUG_RE.match(slug):
        raise KeyError(f"bad case slug {slug!r}")
    return slug


def case_path(slug: str, cases_dir: Union[str, Path, None] = None) -> Path:
    """Folder of a case. Raises KeyError for a bad or unknown slug; never leaves `cases_dir`."""
    base = Path(cases_dir) if cases_dir is not None else CASES_DIR
    root = base / _check_slug(slug)
    if not (root / "case.yaml").is_file():
        raise KeyError(f"no case {slug!r}")
    return root


def _read_meta(root: Path) -> CaseMeta:
    return CaseMeta(**yaml.safe_load((root / "case.yaml").read_text(encoding="utf-8")))


def list_cases(cases_dir: Union[str, Path, None] = None) -> list[CaseMeta]:
    base = Path(cases_dir) if cases_dir is not None else CASES_DIR
    if not base.is_dir():
        return []
    out = [_read_meta(d) for d in sorted(base.iterdir()) if d.is_dir() and (d / "case.yaml").is_file()]
    return sorted(out, key=lambda m: m.slug)


def _opt(p: Path) -> Optional[str]:
    return p.read_text(encoding="utf-8") if p.is_file() else None


def load_rubric(slug: str, cases_dir: Union[str, Path, None] = None) -> Optional[str]:
    """The hidden rubric text, or None. Call this only when the hour is over."""
    return _opt(case_path(slug, cases_dir) / "_interviewer" / "rubric.md")


def load_case(slug: str, cases_dir: Union[str, Path, None] = None, include_rubric: bool = False) -> CasePack:
    """Load `cases/<slug>/`. `rubric` stays None unless `include_rubric=True`."""
    root = case_path(slug, cases_dir)
    xlsx = root / "problem.xlsx"
    return CasePack(
        meta=_read_meta(root),
        root=root,
        problem_md=(root / "problem.md").read_text(encoding="utf-8"),
        problem_xlsx=xlsx if xlsx.is_file() else None,
        coach_notes=_opt(root / "coach-notes.md"),
        rubric=load_rubric(slug, cases_dir) if include_rubric else None,
    )


def render_index(cases_dir: Union[str, Path, None] = None) -> str:
    lines = ["# Cases", "", "One line per bundled case: slug, title, difficulty, summary.", ""]
    for m in sorted(list_cases(cases_dir), key=lambda m: (_DIFF_ORDER.get(m.difficulty, 9), m.slug)):
        lines.append(f"- `{m.slug}` · {m.title} · {m.difficulty} · {m.summary}")
    return "\n".join(lines) + "\n"


def write_index(cases_dir: Union[str, Path, None] = None) -> Path:
    base = Path(cases_dir) if cases_dir is not None else CASES_DIR
    p = base / "INDEX.md"
    p.write_text(render_index(base), encoding="utf-8")
    return p


def save_case(spec: CaseSpec, out_dir: Union[str, Path] = CASES_DIR, overwrite: bool = False) -> Path:
    """Write the full pack for a generated spec (problem.md, problem.xlsx, coach-notes, rubric, case.yaml)."""
    from generator.export import export_case

    root = export_case(spec, Path(out_dir), overwrite=overwrite)
    if Path(out_dir).resolve() == Path(CASES_DIR).resolve():
        write_index(out_dir)
    return root
