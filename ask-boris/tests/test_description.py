"""The project description, ask-boris/platform.yaml (contract C-001).

R-025: "Given this project's description, when it is read, then it names
the command that runs the tests and the command that runs the eval set."
R-023: "the description states a budget".
"""

from pathlib import Path

import pytest
import yaml

PROJECT_DIR = Path(__file__).resolve().parent.parent


def _description() -> dict:
    return yaml.safe_load((PROJECT_DIR / "platform.yaml").read_text(encoding="utf-8"))


def test_r025_description_names_this_project_and_its_service():
    d = _description()
    assert d["schema_version"] == 1
    assert d["project"] == PROJECT_DIR.name == "ask-boris"
    assert d["service"] == "api"
    assert d["target"] == "railway"


def test_r025_description_names_the_test_command_and_it_exists():
    command = _description()["tests"]
    assert command.strip()
    # The command is run by `sh -c` in this folder (C-001). It must point at
    # a file that is really there, or the gate would fail on a typing slip.
    script = command.split()[-1]
    assert (PROJECT_DIR / script).is_file()


@pytest.mark.xfail(
    strict=True,
    reason=(
        "R-025 is not yet met in full: the eval command is added with the eval "
        "set (design tasks T-13 and T-14). Naming it before the harness's "
        "evals/bin/run-evals.sh exists would fail the gate's evals job on main."
    ),
)
def test_r025_description_names_the_eval_command():
    assert _description().get("evals", "").strip()


def test_r023_description_states_the_memory_budget():
    # SPEC.md R-023: starting value 256 MB (amendment S-10).
    assert _description()["memory_budget_mb"] == 256
