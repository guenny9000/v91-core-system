"""
V91 Policy Loader
Loads the policy specification from the markdown file and provides a simple dict API.
"""
import pathlib
from typing import Dict, Any

def _find_policy_path() -> pathlib.Path:
    """Search this package and its parent folders for the policy specification."""
    here = pathlib.Path(__file__).resolve()
    searched = []
    for parent in list(here.parents)[:5]:
        candidate = parent / "V91_policy_spec.md"
        searched.append(candidate)
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        "Policy file not found. Searched: " + ", ".join(str(path) for path in searched)
    )


_POLICY_PATH = _find_policy_path()

class PolicyLoader:
    @staticmethod
    def load_policy() -> Dict[str, Any]:
        """Read the markdown policy file and return a structured representation.
        Returns a dict with raw markdown and a list of step titles.
        """
        if not _POLICY_PATH.is_file():
            raise FileNotFoundError(f"Policy file not found: {_POLICY_PATH}")
        content = _POLICY_PATH.read_text(encoding="utf-8")
        steps = []
        for line in content.splitlines():
            stripped = line.strip()
            # capture lines that start with a digit and a period (1., 2., ... 7.)
            if any(stripped.startswith(f"{n}.") for n in range(1, 8)):
                parts = stripped.split(" ", 1)
                if len(parts) == 2:
                    steps.append(parts[1])
        return {"raw": content, "steps": steps}
