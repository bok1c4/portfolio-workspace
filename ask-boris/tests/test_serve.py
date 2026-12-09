"""The program that starts the service, and the passages the build puts in
the image (design task T-14, its later part; docs/design.md, "Deployment
and operations": "Start", "The server", "In the image").

SPEC.md R-017 (the start-up checks, T-12, run before anything is served),
R-039 (production on the fixed checks: the eval set is not read, S-66),
R-024 (nothing is contacted at start), R-027 and R-044 (the server's
options), and R-018 (the passages are the pinned ones).

The server itself is never started here: `serve.main` is given a stand-in
for it. Nothing leaves the machine and no real key is used.
"""

from pathlib import Path

import psycopg
import pytest
from test_sources import PIN_FILE, _github

from ask_boris import chunker, image, serve, sources

STAGE_A = """\
cases:
  - id: e2-01
    requirements: [R-002]
    entry_point: answer
    checks: [outcome_is]
"""

# A made-up address in a range reserved for documentation: never reached.
KEY = "postgresql://serving:not-a-real-password@192.0.2.10:5432/example"


def _passages(*, synthetic=False):
    return chunker.chunk(
        chunker.Source(
            kind="repository",
            repository="bok1c4/portfolio-workspace",
            commit="a" * 40,
            path="ask-boris/evals/synthetic/x.md" if synthetic else "docs/x.md",
            text="# X\n\nSome text.\n",
            synthetic=synthetic,
        )
    )


@pytest.fixture
def folder(tmp_path):
    """The project's folder as the image holds it."""
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources" / "index-version").write_text("v-recorded\n", encoding="utf-8")
    image.write(_passages(), tmp_path / image.PASSAGES)
    return tmp_path


class Server:
    """Stands in for the server: records what it was asked to run."""

    def __init__(self):
        self.runs = []

    def __call__(self, app, **options):
        self.runs.append((app, options))


def _start(folder, eval_set=None, **environ):
    if eval_set is not None:
        (folder / "evals").mkdir(exist_ok=True)
        (folder / "evals" / "eval-set.yaml").write_text(eval_set, encoding="utf-8")
    environ = {"PLATFORM_ENVIRONMENT": "production", "DATABASE_URL": KEY, "PORT": "8123"} | environ
    environ = {k: v for k, v in environ.items() if v is not None}
    server = Server()
    # Telemetry's setup changes the process; it is left out of these tests.
    code = serve.main(root=folder, environ=environ, run=server, setup=lambda: None)
    return code, server


@pytest.fixture(autouse=True)
def no_connection(monkeypatch):
    """Starting the service opens no database connection (R-024)."""

    def refuse(*args, **kwargs):
        raise AssertionError("a connection was opened at start")

    monkeypatch.setattr(psycopg, "connect", refuse)


# --- R-039: production on the fixed checks (S-66) -----------------------------------


def test_r039_production_with_an_eval_set_in_stage_a_serves(folder):
    code, server = _start(folder, eval_set=STAGE_A)
    assert code == 0 and len(server.runs) == 1


def test_r039_production_serves_with_no_eval_set_in_the_image(folder):
    # The image no longer carries the eval set (docs/design.md, "In the image").
    code, server = _start(folder)
    assert code == 0 and len(server.runs) == 1
    assert "EVAL_SET" not in vars(serve)


# --- R-017: the start-up checks run before anything is served ------------------------


def test_r017_production_with_a_synthetic_passage_in_the_image_does_not_serve(folder, capsys):
    image.write([*_passages(), *_passages(synthetic=True)], folder / image.PASSAGES)
    code, server = _start(folder)
    assert code == 2 and server.runs == []
    assert "R-017" in capsys.readouterr().err


def test_r017_an_environment_that_is_neither_does_not_serve(folder):
    code, server = _start(folder, PLATFORM_ENVIRONMENT="prod")
    assert code == 2 and server.runs == []


def test_r017_without_the_images_passages_it_does_not_serve(folder, capsys):
    (folder / image.PASSAGES).unlink()
    code, server = _start(folder)
    assert code == 2 and server.runs == []
    assert image.PASSAGES.name in capsys.readouterr().err


def test_r017_production_without_a_synthetic_passage_serves(folder):
    code, server = _start(folder)
    assert code == 0
    (run,) = server.runs
    assert run[0] is not None


def test_r017_development_serves_with_synthetic_passages(folder):
    image.write([*_passages(), *_passages(synthetic=True)], folder / image.PASSAGES)
    code, server = _start(folder, PLATFORM_ENVIRONMENT="development")
    assert code == 0 and len(server.runs) == 1


# --- R-027, R-044: the server's options ----------------------------------------------


def test_r044_r027_the_server_writes_no_access_log_and_trusts_no_proxy_header(folder):
    _, server = _start(folder)
    ((_, options),) = server.runs
    assert options["access_log"] is False and options["proxy_headers"] is False
    assert options["host"] == "0.0.0.0" and options["port"] == 8123


def test_r044_without_a_port_the_server_listens_on_8080(folder):
    _, server = _start(folder, PORT=None)
    ((_, options),) = server.runs
    assert options["port"] == 8080


# --- R-024, R-044: what is read, and what is never printed ---------------------------


def test_r024_without_the_serving_key_it_does_not_serve_and_names_the_key(folder, capsys):
    code, server = _start(folder, DATABASE_URL=None)
    assert code == 2 and server.runs == []
    assert "DATABASE_URL" in capsys.readouterr().err


def test_r044_no_key_is_printed_whatever_happens(folder, capsys):
    _start(folder, PLATFORM_ENVIRONMENT="prod")
    _start(folder)
    printed = capsys.readouterr()
    assert "not-a-real-password" not in printed.out + printed.err
    assert "192.0.2.10" not in printed.out + printed.err


def test_r024_the_writer_key_is_never_read(folder, monkeypatch):
    # The serving process holds the serving role only (C011-8, S-42).
    code, server = _start(folder, DATABASE_WRITER_URL="postgresql://writer@192.0.2.11/x")
    assert code == 0
    assert "DATABASE_WRITER_URL" not in serve.READ_SETTINGS


# --- R-048: the question log's switch (S-71) -------------------------------------------


@pytest.mark.parametrize(
    ("environment", "setting", "said"),
    [
        ("production", "on", "on"),
        ("production", None, "off"),
        ("production", "yes", "off"),
        ("development", "on", "off"),
    ],
)
def test_r048_it_says_whether_the_question_log_is_on(folder, capsys, environment, setting, said):
    code, server = _start(folder, PLATFORM_ENVIRONMENT=environment, QUESTION_LOG=setting)
    assert code == 0
    assert f"serve: question log: {said}" in capsys.readouterr().out


def test_r048_the_switch_is_a_setting_it_reads():
    assert "QUESTION_LOG" in serve.READ_SETTINGS


# --- R-018, R-017: the passages the build puts in the image ---------------------------


def test_r018_the_image_holds_the_pinned_passages_for_production(tmp_path):
    pin = tmp_path / "sources.yaml"
    pin.write_text(PIN_FILE, encoding="utf-8")
    out = tmp_path / "passages.json"
    assert image.main(["--pin-file", str(pin), "--out", str(out)], github=_github()) == 0
    read = sources.read(sources.load(PIN_FILE), _github(), development=False)
    expected = [p for s in read for p in chunker.chunk(s)]
    assert image.read(out) == expected
    assert not any(p.synthetic for p in image.read(out))


def test_r018_a_passage_reads_back_exactly_as_it_was_written(tmp_path):
    passages = [*_passages(), *_passages(synthetic=True)]
    image.write(passages, tmp_path / "p.json")
    assert image.read(tmp_path / "p.json") == passages


def test_r018_a_source_that_cannot_be_read_fails_the_image_command(tmp_path, capsys):
    pin = tmp_path / "sources.yaml"
    pin.write_text(PIN_FILE, encoding="utf-8")

    class Unreadable:
        def archive(self, repository, commit):
            raise sources.SourceUnreadable(f"{repository}: its archive cannot be read")

        def on_default_branch(self, repository, commit):
            return True

    out = tmp_path / "passages.json"
    code = image.main(["--pin-file", str(pin), "--out", str(out)], github=Unreadable())
    assert code == 1 and not out.exists()
    assert "cannot be read" in capsys.readouterr().err


def test_r018_the_passages_file_name_is_fixed():
    assert image.PASSAGES == Path("build") / "passages.json"
