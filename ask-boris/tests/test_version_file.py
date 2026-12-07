"""The recorded index version and the command that writes and checks it:
the rest of design task T-04.

docs/design.md, "Updating the index": "A keyless command computes it and
writes it to `sources/index-version`", and "The keyless command prints the
estimate". SPEC.md R-018 and R-019.

The command reads the sources through the source reader; here it is given
the made-up repositories of tests/test_sources.py. Nothing leaves the
machine and no key is used.
"""

import os
import re
from pathlib import Path

import pytest
from portfolio_platform import models
from test_sources import COMMIT, OTHER, OTHER_COMMIT, PIN_FILE, THIS, FakeGitHub, _github

from ask_boris import chunker, sources, version_file

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = Path(os.environ.get("ASK_BORIS_REPOSITORY") or ROOT.parent)
PLATFORM_CONFIG = REPOSITORY / "platform" / "config" / "models.yaml"

CONFIG = """\
route:
  embedding: "workers-ai/@cf/baai/bge-m3"
rates:
  "workers-ai/@cf/baai/bge-m3":
    in: 1075
    out: 1075
"""


def _expected_version(github: FakeGitHub) -> str:
    read = sources.read(sources.load(PIN_FILE), github, development=False)
    passages = [p for s in read for p in chunker.chunk(s)]
    return chunker.index_version(passages, models.EMBEDDING_MODEL)


@pytest.fixture
def files(tmp_path):
    pin = tmp_path / "sources.yaml"
    pin.write_text(PIN_FILE, encoding="utf-8")
    config = tmp_path / "models.yaml"
    config.write_text(CONFIG, encoding="utf-8")
    return {
        "pin": pin,
        "version": tmp_path / "index-version",
        "config": config,
        "evalset": tmp_path / "eval-set.yaml",
    }


def _run(files, command: str, github=None) -> int:
    return version_file.main(
        [
            command,
            "--pin-file",
            str(files["pin"]),
            "--version-file",
            str(files["version"]),
            "--platform-config",
            str(files["config"]),
            "--eval-set",
            str(files["evalset"]),
        ],
        github=github or _github(),
    )


# --- R-018: the version is computed from the pinned sources and recorded --------


def test_r018_the_version_is_the_one_the_updater_computes_from_the_pinned_sources():
    computed = version_file.compute(
        sources.load(PIN_FILE), _github(), units_per_million_tokens=1075
    )
    assert computed.version == _expected_version(_github())


def test_r018_synthetic_sources_do_not_change_the_version():
    pins = sources.load(PIN_FILE)
    with_synthetic = _github()
    without = _github()
    del without.files[(THIS, COMMIT)]["ask-boris/evals/synthetic/injected.md"]
    text = PIN_FILE.replace(
        '  - kind: synthetic\n    include: ["ask-boris/evals/synthetic/**/*.md"]\n', ""
    )
    first = version_file.compute(pins, with_synthetic, units_per_million_tokens=1075)
    second = version_file.compute(sources.load(text), without, units_per_million_tokens=1075)
    assert first.version == second.version


def test_r018_a_changed_source_changes_the_version():
    changed = _github()
    changed.files[(THIS, COMMIT)]["ask-boris/SPEC.md"] += "\nOne more line.\n"
    pins = sources.load(PIN_FILE)
    assert (
        version_file.compute(pins, _github(), units_per_million_tokens=1075).version
        != version_file.compute(pins, changed, units_per_million_tokens=1075).version
    )


def test_r018_write_records_the_version_in_its_file(files, capsys):
    assert _run(files, "write") == 0
    assert files["version"].read_text(encoding="utf-8") == _expected_version(_github()) + "\n"
    assert _expected_version(_github()) in capsys.readouterr().out


def test_r018_check_passes_when_the_recorded_version_is_the_computed_one(files, capsys):
    _run(files, "write")
    assert _run(files, "check") == 0
    capsys.readouterr()


def test_r018_check_fails_when_a_source_changed_and_says_what_to_run(files, capsys):
    _run(files, "write")
    changed = _github()
    changed.files[(THIS, COMMIT)]["ask-boris/SPEC.md"] += "\nOne more line.\n"
    assert _run(files, "check", changed) == 1
    said = capsys.readouterr().err
    assert "differs" in said
    assert "write" in said


def test_r018_check_fails_when_nothing_is_recorded(files, capsys):
    assert _run(files, "check") == 1
    assert "no recorded version" in capsys.readouterr().err


def test_r018_check_writes_nothing(files, capsys):
    _run(files, "check")
    assert not files["version"].exists()
    capsys.readouterr()


def test_r018_a_source_that_cannot_be_read_fails_the_command_and_says_which(files, capsys):
    github = _github()
    del github.files[(THIS, COMMIT)]
    assert _run(files, "write", github) == 1
    assert THIS in capsys.readouterr().err
    assert not files["version"].exists()


def test_r018_the_command_reads_github_without_a_key_by_default(monkeypatch, files):
    made = []

    class Recording(FakeGitHub):
        def __init__(self, **given):
            made.append(given)
            base = _github()
            super().__init__(base.files)

    monkeypatch.setattr(sources, "PublicGitHub", Recording)
    version_file.main(
        [
            "check",
            "--pin-file",
            str(files["pin"]),
            "--version-file",
            str(files["version"]),
            "--platform-config",
            str(files["config"]),
        ]
    )
    assert made == [{}]


# --- R-019: the estimate and the maximum, from platform's rate -------------------


def test_r019_the_rate_is_read_from_platforms_configuration():
    assert version_file.embedding_rate(CONFIG) == 1075


def test_r019_the_rate_in_platforms_own_file_is_found():
    if not PLATFORM_CONFIG.is_file():
        pytest.skip("the tests are not running inside the repository")
    rate = version_file.embedding_rate(PLATFORM_CONFIG.read_text(encoding="utf-8"))
    assert rate > 0


@pytest.mark.parametrize(
    "config",
    [
        "rates: {}\n",
        'rates:\n  "workers-ai/@cf/baai/bge-m3":\n    out: 1075\n',
        'rates:\n  "workers-ai/@cf/baai/bge-m3":\n    in: "many"\n',
        "rates: [\n",
    ],
    ids=["no rate", "no rate in", "not a number", "not YAML"],
)
def test_r019_a_configuration_without_the_embedding_rate_fails(config):
    with pytest.raises(version_file.ConfigurationInvalid, match="bge-m3"):
        version_file.embedding_rate(config)


def test_r019_the_estimate_and_the_maximum_follow_the_rule():
    computed = version_file.compute(
        sources.load(PIN_FILE), _github(), units_per_million_tokens=1075
    )
    read = sources.read(sources.load(PIN_FILE), _github(), development=False)
    passages = [p for s in read for p in chunker.chunk(s)]
    assert computed.estimated_units == chunker.estimate_units(
        passages, units_per_million_tokens=1075
    )
    assert computed.maximum_units == chunker.update_maximum(computed.estimated_units)
    assert computed.passages == len(passages)


def test_r019_the_command_prints_the_estimate_and_the_maximum(files, capsys):
    _run(files, "write")
    printed = capsys.readouterr().out
    assert "estimate" in printed
    assert "maximum" in printed


def test_r019_a_maximum_above_the_ceiling_fails_the_command(files, capsys):
    # About 1,500,000 characters at 1,075 units per million tokens: an
    # estimate of about 400 units, a maximum of 600; at ten times the rate
    # the rule passes 750.
    files["config"].write_text(CONFIG.replace("in: 1075", "in: 10750"), encoding="utf-8")
    github = _github()
    github.files[(THIS, COMMIT)]["ask-boris/LARGE.md"] = "# Large\n\n" + "word " * 300_000
    assert _run(files, "write", github) == 1
    assert "750" in capsys.readouterr().err
    assert not files["version"].exists()


# --- S-35: an eval case names a source by its link at the pin ---------------------


def _link(repository: str, path: str) -> str:
    """The link of the first passage of a file of the made-up repositories."""
    read = sources.read(sources.load(PIN_FILE), _github(), development=False)
    for source in read:
        if (source.repository, source.path) == (repository, path):
            return chunker.chunk(source)[0].url
    raise AssertionError(f"no such file: {repository} {path}")


def _at(link: str, commit: str) -> str:
    return re.sub(r"/blob/[0-9a-f]{40}/", f"/blob/{commit}/", link)


EVAL_SET = """\
cases:
  - id: e1-01
    expected:
      sources_required: ["{required}"]
  - id: e2-01
    expected:
      sources_required: ["{required}"]
      sources_allowed: ["{required}", "{allowed}"]
      source_patterns: ["https://github\\\\.com/[^/]+/[^/]+/blob/[0-9a-f]{{40}}/.+"]
"""


def _eval_set(required: str, allowed: str) -> str:
    return EVAL_SET.format(required=required, allowed=allowed)


def test_r036_s35_write_moves_every_expected_source_to_its_repositorys_pin(files, capsys):
    old = "c" * 40
    required = _link(THIS, "ask-boris/SPEC.md")
    allowed = _link(OTHER, "README.md")
    files["evalset"].write_text(_eval_set(_at(required, old), _at(allowed, old)), encoding="utf-8")
    assert _run(files, "write") == 0
    written = files["evalset"].read_text(encoding="utf-8")
    assert written == _eval_set(_at(required, COMMIT), _at(allowed, OTHER_COMMIT))
    assert "4 expected sources" in capsys.readouterr().out


def test_r036_s35_write_leaves_a_pattern_and_the_rest_of_the_file_alone(files, capsys):
    text = _eval_set(_link(THIS, "ask-boris/SPEC.md"), _link(OTHER, "README.md"))
    files["evalset"].write_text(text, encoding="utf-8")
    assert _run(files, "write") == 0
    assert files["evalset"].read_text(encoding="utf-8") == text
    assert "[0-9a-f]{40}" in text
    capsys.readouterr()


def test_r036_s35_check_passes_when_every_expected_source_is_a_link_at_the_pin(files, capsys):
    text = _eval_set(_link(THIS, "ask-boris/SPEC.md"), _link(OTHER, "README.md"))
    files["evalset"].write_text(text, encoding="utf-8")
    _run(files, "write")
    assert _run(files, "check") == 0
    capsys.readouterr()


def test_r036_s35_check_fails_when_an_expected_source_is_not_at_the_pin(files, capsys):
    _run(files, "write")
    stale = _at(_link(THIS, "ask-boris/SPEC.md"), "c" * 40)
    files["evalset"].write_text(_eval_set(stale, _link(OTHER, "README.md")), encoding="utf-8")
    assert _run(files, "check") == 1
    said = capsys.readouterr().err
    assert stale in said and "write" in said
    # A check writes nothing.
    assert stale in files["evalset"].read_text(encoding="utf-8")


def test_r036_s35_check_fails_when_an_expected_source_is_no_passages_link(files, capsys):
    _run(files, "write")
    renamed = _link(THIS, "ask-boris/SPEC.md").replace("#r-001", "#r-001-renamed")
    files["evalset"].write_text(_eval_set(renamed, _link(OTHER, "README.md")), encoding="utf-8")
    assert _run(files, "check") == 1
    said = capsys.readouterr().err
    assert renamed in said and "no passage" in said


def test_r036_s35_an_expected_source_of_a_repository_that_is_not_pinned_fails(files, capsys):
    unpinned = "https://github.com/example-owner/elsewhere/blob/" + "d" * 40 + "/README.md"
    files["evalset"].write_text(_eval_set(unpinned, _link(OTHER, "README.md")), encoding="utf-8")
    assert _run(files, "write") == 1
    assert "example-owner/elsewhere" in capsys.readouterr().err


# --- R-019: the eval set states at least the maximum the rule gives --------------


def _with_prepare(text: str, max_units: int) -> str:
    return f'prepare: {{callable: "ask_boris.evals:prepare", max_units: {max_units}}}\n' + text


def test_r019_check_fails_when_the_eval_sets_maximum_is_below_the_rule(files, capsys):
    text = _eval_set(_link(THIS, "ask-boris/SPEC.md"), _link(OTHER, "README.md"))
    files["evalset"].write_text(_with_prepare(text, 49), encoding="utf-8")
    _run(files, "write")
    assert _run(files, "check") == 1
    said = capsys.readouterr().err
    assert "49" in said and "50" in said


def test_r019_check_passes_when_the_eval_sets_maximum_meets_the_rule(files, capsys):
    text = _eval_set(_link(THIS, "ask-boris/SPEC.md"), _link(OTHER, "README.md"))
    files["evalset"].write_text(_with_prepare(text, 50), encoding="utf-8")
    _run(files, "write")
    assert _run(files, "check") == 0
    capsys.readouterr()


# --- S-53: a retrieval case's expected source may be a document ------------------


def test_r036_s53_check_passes_for_a_document_a_passage_is_in(files, capsys):
    document = _link(THIS, "ask-boris/SPEC.md").split("#")[0]
    files["evalset"].write_text(_eval_set(document, _link(OTHER, "README.md")), encoding="utf-8")
    _run(files, "write")
    assert _run(files, "check") == 0
    capsys.readouterr()


def test_r036_s53_check_fails_for_a_document_no_passage_is_in(files, capsys):
    missing = _link(THIS, "ask-boris/SPEC.md").split("#")[0].replace("SPEC.md", "GONE.md")
    files["evalset"].write_text(_eval_set(missing, _link(OTHER, "README.md")), encoding="utf-8")
    _run(files, "write")
    assert _run(files, "check") == 1
    assert "GONE.md" in capsys.readouterr().err
