"""The project description, odoo-copilot/platform.yaml (contract C-001)."""

from pathlib import Path

import yaml

PROJECT_DIR = Path(__file__).resolve().parent.parent


def _description() -> dict:
    return yaml.safe_load((PROJECT_DIR / "platform.yaml").read_text(encoding="utf-8"))


def test_r042_r113_the_gate_runs_this_folders_tests():
    d = _description()
    assert d["schema_version"] == 1
    assert d["project"] == PROJECT_DIR.name == "odoo-copilot"
    assert d["service"] == "backend"
    command = d["tests"].split()
    # Run by `sh -c` in this folder (C-001): the script must really be there.
    assert command[:1] == ["sh"]
    assert (PROJECT_DIR / command[-1]).is_file()


def test_r124_nothing_is_deployed_while_no_eval_gated_deploy_exists():
    # R-124: a version reaches the cluster only after its eval run passed.
    # Neither the cluster target (platform OQ-090) nor the promoted ref
    # (platform OQ-088) exists yet, so the gate must deploy nothing: the
    # target is `none`, and no keys or release command are named.
    d = _description()
    assert d["target"] == "none"
    for field in ("keys", "release", "memory_budget_mb", "build_paths"):
        assert field not in d


def test_r113_the_description_names_no_model():
    text = (PROJECT_DIR / "platform.yaml").read_text(encoding="utf-8").lower()
    assert "model" not in text
