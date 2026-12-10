"""agent-build-coach: library code shared by the plugin tests, the case generator and the web UI."""
from pathlib import Path

COACH_MODEL = "claude-opus-5-5"
AGENT_MODEL = "claude-opus-5-5"
USER_SIM_MODEL = "claude-haiku-5-5"
JUDGE_MODEL = "claude-sonnet-5-5"
MAX_TOKENS = 16000

REPO_ROOT = Path(__file__).resolve().parent.parent
METHOD_DIR = REPO_ROOT / "plugin" / "skills" / "coach" / "method"
CASES_DIR = REPO_ROOT / "cases"

__version__ = "0.1.0"
