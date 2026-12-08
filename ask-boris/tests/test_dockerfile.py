"""The image's build (design task T-14, its later part; docs/design.md,
"Deployment and operations": "Image", "Start", and "Data": "In the image").

The Dockerfile is read as text: building it reads GitHub and takes
minutes, so the build itself is run by hand and by the deploy, not here.
The build context is the repository's root (OPEN_QUESTIONS.md, OQ-039;
S-67), so paths in it start at the root.

SPEC.md R-018 (the version in the image is the recorded one), R-017 (the
image holds no synthetic passage), R-029 (models only through platform's
library, at the same commit), R-039 (the image carries no eval set since
S-66), R-024 (the start program, which contacts nothing at start) and
R-044 (no key in the image).
"""

import re
from pathlib import Path

DOCKERFILE = Path(__file__).resolve().parent.parent / "Dockerfile"


def _instructions() -> list[str]:
    """Each instruction on one line, comments and blank lines left out."""
    text = DOCKERFILE.read_text(encoding="utf-8")
    joined = re.sub(r"\\\n", " ", text)
    lines = [line.strip() for line in joined.splitlines()]
    return [line for line in lines if line and not line.startswith("#")]


def _stages() -> list[list[str]]:
    stages: list[list[str]] = []
    for line in _instructions():
        if line.upper().startswith("FROM "):
            stages.append([])
        stages[-1].append(line)
    return stages


def _runs(stage: list[str]) -> list[str]:
    return [line for line in stage if line.upper().startswith("RUN ")]


def test_r018_every_stage_starts_from_python_3_12_pinned_by_digest():
    froms = [stage[0] for stage in _stages()]
    assert len(froms) == 2
    for line in froms:
        assert re.match(r"FROM python:3\.12-slim-\w+@sha256:[0-9a-f]{64}( AS \w+)?$", line)


def test_r018_the_build_checks_the_recorded_version_before_it_writes_the_passages():
    runs = " ".join(_runs(_stages()[0]))
    check = runs.find("python -m ask_boris.version_file check")
    write = runs.find("python -m ask_boris.image")
    assert 0 <= check < write


def test_r029_platforms_library_is_installed_from_this_commit_never_from_the_index():
    build = _stages()[0]
    assert "COPY platform/lib/python platform/lib/python" in build
    installs = [run for run in _runs(build) if "platform/lib/python" in run]
    assert installs and all("--no-index" in run for run in installs)


def test_r029_every_package_from_the_index_is_installed_from_a_lock_with_hashes():
    for run in _runs(_stages()[0]):
        if "pip install" not in run:
            continue
        for command in run.split("&&"):
            if "pip install" in command and "--no-index" not in command:
                assert "--require-hashes" in command and " -r " in command, command


def test_r039_r017_the_final_image_holds_the_passages_and_the_version_and_no_eval_set():
    final = " ".join(_stages()[1])
    assert "build/passages.json" in final
    assert "sources/index-version" in final
    assert "evals" not in final
    assert "synthetic" not in final


def test_r024_the_image_runs_the_start_program():
    final = _stages()[1]
    assert final[-1] == 'CMD ["python", "-m", "ask_boris.serve"]'


def test_r044_no_key_is_named_or_set_in_the_image():
    for line in _instructions():
        upper = line.upper()
        if upper.startswith(("ENV ", "ARG ")):
            assert not re.search(r"KEY|TOKEN|SECRET|PASSWORD|DATABASE", upper), line
        assert ".env" not in line, line
