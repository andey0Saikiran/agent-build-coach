"""Pydantic models shared by the method loader, the case generator and the web UI. See CONTRACTS.md."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class CaseMeta(BaseModel):
    """case.yaml"""

    model_config = ConfigDict(extra="ignore")

    slug: str
    title: str
    company: str
    agent_name: str
    channel: str = "voice"
    user_role: str = "caller"
    handover_name: str = "handover"
    tabs: list[str] = Field(default_factory=list)
    has_test_scenarios: bool = False
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    tags: list[str] = Field(default_factory=list)
    zero_leading_fields: list[str] = Field(default_factory=list)
    summary: str = ""

    @field_validator("slug")
    @classmethod
    def _slug(cls, v: str) -> str:
        if not SLUG_RE.match(v):
            raise ValueError(f"slug must match [a-z0-9-]+ without leading or trailing dash: {v!r}")
        return v


class CasePack(BaseModel):
    """A case folder, loaded."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    meta: CaseMeta
    root: Path
    problem_md: str
    problem_xlsx: Optional[Path] = None
    coach_notes: Optional[str] = None
    rubric: Optional[str] = None


class Beat(BaseModel):
    id: str
    step: int = Field(ge=0, le=6)
    title: str
    kind: Literal["prompt", "think", "check", "say", "teach"]
    closing: Literal["done", "done_paste", "question", "next"]
    optional: bool = False
    slots: list[str] = Field(default_factory=list)
    max_blocks: int = 1
    extended: bool = False  # word cap 170 instead of 120

    @field_validator("id")
    @classmethod
    def _id(cls, v: str) -> str:
        if not re.match(r"^\d{1,2}[ab]?$", v):
            raise ValueError(f"bad beat id {v!r}")
        return v


# ---------- generator model ----------


class Rule(BaseModel):
    id: str
    text: str
    kind: Literal["code", "prompt"]
    never_break: bool = False


class Tool(BaseModel):
    name: str
    description: str
    inputs: list[str] = Field(default_factory=list)
    writes: Optional[str] = None  # what it changes in the data; None for read-only tools


class Entity(BaseModel):
    name: str
    columns: list[str]
    rows: list[list[str]]

    @model_validator(mode="after")
    def _shape(self) -> "Entity":
        for i, row in enumerate(self.rows):
            if len(row) != len(self.columns):
                raise ValueError(f"entity {self.name}: row {i} has {len(row)} cells, expected {len(self.columns)}")
        return self


class Ambiguity(BaseModel):
    question: str
    answer: str


class Scenario(BaseModel):
    id: str
    user_goal: str
    script: list[str] = Field(default_factory=list)
    expected_end_state: str


_TOOLISH = re.compile(
    r"\b(?:calls?|invokes?|runs?)\s+`?[a-z_]+\(|\btool\b|\bsays?\s+['\"]|\bpolitely\b|\boffers?\b",
    re.I,
)


class CaseSpec(BaseModel):
    """What the case generator produces, before it is written as a case pack."""

    slug: str
    title: str
    company: str
    agent_name: str
    channel: str = "voice"
    user_role: str = "caller"
    handover_name: str = "handover"
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    tags: list[str] = Field(default_factory=list)
    summary: str
    goal: str
    today: Optional[str] = None
    rules: list[Rule]
    tools: list[Tool] = Field(default_factory=list)
    entities: list[Entity]
    ambiguities: list[Ambiguity]
    scenarios: list[Scenario]
    riskiest: list[str] = Field(default_factory=list)  # three scenario ids to play by hand
    reference_close: Optional[str] = None
    rubric: Optional[str] = None
    unchecked_by_code: list[str] = Field(default_factory=list)  # checks that need the transcript, not data or the tool log
    review_notes: list[str] = Field(default_factory=list)  # non-blocking critic notes, for the coach

    @field_validator("slug")
    @classmethod
    def _slug(cls, v: str) -> str:
        if not SLUG_RE.match(v):
            raise ValueError(f"slug must match [a-z0-9-]+: {v!r}")
        return v

    @model_validator(mode="after")
    def _checks(self) -> "CaseSpec":
        rule_ids = [r.id for r in self.rules]
        if len(set(rule_ids)) != len(rule_ids):
            raise ValueError("rule ids must be unique")
        sc_ids = [s.id for s in self.scenarios]
        if len(set(sc_ids)) != len(sc_ids):
            raise ValueError("scenario ids must be unique")
        if not any(r.kind == "code" for r in self.rules):
            raise ValueError("at least one rule must be kind=code")
        if not any(r.never_break for r in self.rules):
            raise ValueError("at least one rule must be never_break")
        if len(self.ambiguities) < 3:
            raise ValueError("at least 3 ambiguities are needed so step 1 has questions worth asking")
        if len(self.scenarios) < 6:
            raise ValueError("at least 6 scenarios are needed")
        missing = [i for i in self.riskiest if i not in sc_ids]
        if missing:
            raise ValueError(f"riskiest ids not in scenarios: {missing}")
        return self

    def zero_leading_fields(self) -> list[str]:
        """Columns of any entity where some value starts with 0, has more than one char and is all digits."""
        out: list[str] = []
        for e in self.entities:
            for j, col in enumerate(e.columns):
                hit = any(len(r[j]) > 1 and r[j].startswith("0") and r[j].isdigit() for r in e.rows)
                if hit and col not in out:
                    out.append(col)
        return out

    def warnings(self) -> list[str]:
        """Soft checks: an expected end state names data and handover, never a tool or a wording."""
        w = [
            f"scenario {s.id}: expected end state looks like it names a tool or a wording"
            for s in self.scenarios
            if _TOOLISH.search(s.expected_end_state)
        ]
        if len(self.riskiest) != 3:
            w.append("riskiest should name exactly three scenario ids")
        return w

    def to_meta(self) -> CaseMeta:
        return CaseMeta(
            slug=self.slug,
            title=self.title,
            company=self.company,
            agent_name=self.agent_name,
            channel=self.channel,
            user_role=self.user_role,
            handover_name=self.handover_name,
            tabs=[e.name for e in self.entities],
            has_test_scenarios=True,
            difficulty=self.difficulty,
            tags=self.tags,
            zero_leading_fields=self.zero_leading_fields(),
            summary=self.summary,
        )
