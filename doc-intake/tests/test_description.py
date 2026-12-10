"""The project description, doc-intake/platform.yaml (contract C-001).

Step 1 of the design deploys nothing (docs/design.md, "Deployment and
operations"): the gate runs this folder's tests, and later its eval set.

R-057: "the project description names only Vercel, Railway inside the
plan's included credit, and platform's library."
"""

import tomllib
from pathlib import Path

import yaml

PROJECT_DIR = Path(__file__).resolve().parent.parent


def _description() -> dict:
    return yaml.safe_load((PROJECT_DIR / "platform.yaml").read_text(encoding="utf-8"))


def test_r057_the_gate_runs_this_folders_tests():
    d = _description()
    assert d["schema_version"] == 1
    assert d["project"] == PROJECT_DIR.name == "doc-intake"
    assert d["service"] == "backend"
    command = d["tests"].split()
    # Run by `sh -c` in this folder (C-001): the script must really be there.
    assert command[:1] == ["sh"]
    assert (PROJECT_DIR / command[-1]).is_file()


def test_r057_step_1_deploys_nothing():
    # Step 1 is measured in development and deploys nothing, so the target is
    # `none` and nothing a deploy would need is named.
    d = _description()
    assert d["target"] == "none"
    for field in ("keys", "release", "memory_budget_mb", "build_paths"):
        assert field not in d


def test_r057_nothing_is_asked_for_that_could_cost_money():
    d = _description()
    assert d["target"] in ("none", "railway", "vercel")
    for field in ("database", "volumes", "always_on"):
        assert field not in d


def test_r057_r065_the_package_depends_only_on_platforms_library_and_pyyaml():
    # Each further package is added by the design task whose code needs it.
    project = tomllib.loads((PROJECT_DIR / "pyproject.toml").read_text(encoding="utf-8"))
    assert project["project"]["dependencies"] == ["portfolio-platform", "pyyaml"]


def test_r065_the_description_names_no_model():
    text = (PROJECT_DIR / "platform.yaml").read_text(encoding="utf-8").lower()
    assert "model" not in text
