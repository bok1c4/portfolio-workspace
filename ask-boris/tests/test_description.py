"""The project description, ask-boris/platform.yaml (contract C-001).

R-025: "Given this project's description, when it is read, then it names
the command that runs the tests and the command that runs the eval set."
R-023: "the description states a budget".
"""

import os
from pathlib import Path

import yaml

PROJECT_DIR = Path(__file__).resolve().parent.parent
# The test command runs a copy of this folder and names the repository.
REPOSITORY = Path(os.environ.get("ASK_BORIS_REPOSITORY") or PROJECT_DIR.parent)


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


def test_r025_description_names_the_eval_command_and_it_runs_this_eval_set():
    # Contract C-005, rule C005-10: `sh ../evals/bin/run-evals.sh <eval set>`,
    # run by `sh -c` in this folder (C-001). The set must be the one here.
    command = _description()["evals"].split()
    assert command[:2] == ["sh", "../evals/bin/run-evals.sh"]
    assert command[2:] == ["evals/eval-set.yaml"]
    assert (PROJECT_DIR / "evals" / "eval-set.yaml").is_file()


def test_r023_description_states_the_memory_budget():
    # SPEC.md R-023: starting value 256 MB (amendment S-10).
    assert _description()["memory_budget_mb"] == 256


def _copied_from_outside_this_folder() -> set[str]:
    """What the Dockerfile copies from the build context (the repository's
    root, S-67), outside this folder: each source of a `COPY` that does not
    copy from another stage."""
    paths = set()
    for line in (PROJECT_DIR / "Dockerfile").read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if not parts or parts[0] != "COPY" or parts[1].startswith("--from="):
            continue
        source = parts[1]
        if source != PROJECT_DIR.name and not source.startswith(PROJECT_DIR.name + "/"):
            paths.add(source)
    return paths


def test_r029_build_paths_are_exactly_what_the_image_is_built_from_outside_this_folder():
    # Contract C-001, `build_paths` (platform ADR-0009): with it the Railway
    # service is built from the repository's root, so platform's library is
    # installed from the same commit (C-009, rule C009-1; S-67), and a change
    # to any path listed redeploys the service.
    copied = _copied_from_outside_this_folder()
    expected = {p + "/**" if (REPOSITORY / p).is_dir() else p for p in copied}
    assert "platform/lib/python/**" in expected
    assert set(_description()["build_paths"]) == expected


def test_r025_description_names_the_release_command_and_it_runs_the_release_script():
    # C-001's field `release` (platform R-083, ADR-0010): the gate's release
    # job runs it on `main`, from this folder, before the version serves.
    # It is this project's release command (design task T-21; S-68).
    command = _description()["release"].split()
    assert command == ["sh", "scripts/release.sh"]
    script = PROJECT_DIR / command[1]
    assert script.is_file()
    assert "python" in script.read_text(encoding="utf-8")
    assert "-m ask_boris.release" in script.read_text(encoding="utf-8")


# The keys the deployed service reads from its host (C-001, `keys`): platform's
# library's two (C-009), the telemetry header (C-002) and the serving role's
# database address (C-011, C011-8). Settings that are not secret are not keys.
SERVICE_KEYS = {
    "CLOUDFLARE_GATEWAY_TOKEN",
    "COUNT_STORE_SECRET",
    "OTEL_EXPORTER_OTLP_HEADERS",
    "DATABASE_URL",
}


def test_r024_description_keys_are_the_serving_keys_and_never_the_writer_key():
    # The service holds the serving role only; the writer key goes to the
    # release job alone (C011-8, C011-19; docs/design.md, "Two database
    # roles").
    keys = _description()["keys"]
    assert len(keys) == len(set(keys))
    assert set(keys) == SERVICE_KEYS
    assert "DATABASE_WRITER_URL" not in keys
