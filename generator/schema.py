"""The generator's data model lives in coachlib.schemas; re-exported here so the generator has one import point."""
from coachlib.schemas import (  # noqa: F401
    Ambiguity,
    CaseMeta,
    CaseSpec,
    Entity,
    Rule,
    Scenario,
    Tool,
)

__all__ = ["Ambiguity", "CaseMeta", "CaseSpec", "Entity", "Rule", "Scenario", "Tool"]
