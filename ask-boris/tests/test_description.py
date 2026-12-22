"""The project description, ask-boris/platform.yaml (contract C-001).

R-025, as S-75 changes it: the description names the command that runs the
tests, and says that nothing of this project is deployed.
"""

from pathlib import Path

import yaml

PROJECT_DIR = Path(__file__).resolve().parent.parent


def _description() -> dict:
    return yaml.safe_load((PROJECT_DIR / "platform.yaml").read_text(encoding="utf-8"))


def test_r025_description_names_this_project_and_its_service():
    d = _description()
    assert d["schema_version"] == 1
    assert d["project"] == PROJECT_DIR.name == "ask-boris"
    assert d["service"] == "api"
    assert d["target"] == "none"


def test_r025_description_names_the_test_command_and_it_exists():
    command = _description()["tests"]
    assert command.strip()
    # The command is run by `sh -c` in this folder (C-001). It must point at
    # a file that is really there, or the gate would fail on a typing slip.
    script = command.split()[-1]
    assert (PROJECT_DIR / script).is_file()


def test_r025_nothing_is_deployed_released_or_evaluated_by_the_gate():
    # S-75 (D-078): the service is retired. No key, release or eval command
    # is named, so a push to main spends no model call and writes no index.
    assert set(_description()) == {"schema_version", "project", "service", "target", "tests"}
