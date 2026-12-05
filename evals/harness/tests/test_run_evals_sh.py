"""Tests of bin/run-evals.sh, the line a project writes as its `evals`
command (C005-10; design task T-01). No network and no real environment: a
stub stands in for the environment's Python.
"""

from __future__ import annotations

import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "bin" / "run-evals.sh"

STUB = """#!/bin/sh
# Stands in for the environment's python: prints what it was asked to do.
echo "stub-python $*"
echo "store-dir ${PLATFORM_STORE_DIR:-none}"
exit ${STUB_STATUS:-0}
"""


def make_environment(root: Path) -> Path:
    bin_dir = root / "venv" / "bin"
    bin_dir.mkdir(parents=True)
    python = bin_dir / "python"
    python.write_text(STUB)
    python.chmod(python.stat().st_mode | stat.S_IXUSR)
    return root / "venv"


def run_script(*args: str, env: dict[str, str]) -> subprocess.CompletedProcess:
    base = {"PATH": os.environ["PATH"]}
    base.update(env)
    return subprocess.run(
        ["sh", str(SCRIPT), *args],
        env=base,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


class RunEvalsScript(unittest.TestCase):
    def test_r001_it_starts_the_run_command_with_the_eval_set(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            venv = make_environment(Path(tmp))
            done = run_script("evals/eval-set.yaml", env={"EVALS_VENV": str(venv)})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("stub-python -m portfolio_evals run evals/eval-set.yaml", done.stdout)

    def test_r009_it_passes_dry_on(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            venv = make_environment(Path(tmp))
            done = run_script("--dry", "evals/eval-set.yaml", env={"EVALS_VENV": str(venv)})
        self.assertIn("stub-python -m portfolio_evals run --dry evals/eval-set.yaml", done.stdout)

    def test_r024_its_status_is_the_commands_status(self) -> None:
        for status in (0, 1, 2, 3, 4):
            with self.subTest(status=status):
                with tempfile.TemporaryDirectory() as tmp:
                    venv = make_environment(Path(tmp))
                    done = run_script(
                        "evals/eval-set.yaml",
                        env={"EVALS_VENV": str(venv), "STUB_STATUS": str(status)},
                    )
                self.assertEqual(done.returncode, status)

    def test_r024_without_an_environment_it_installs_nothing_and_fails(self) -> None:
        # Design, "Spelling left to the design by C-005": a missing
        # environment is an error and nothing is installed, so a forgotten
        # install step cannot turn into an install beside the keys.
        done = run_script("evals/eval-set.yaml", env={})
        self.assertEqual(done.returncode, 4)
        self.assertIn("EVALS_VENV", done.stderr)
        self.assertNotIn("stub-python", done.stdout)

    def test_r024_an_environment_without_python_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            done = run_script("evals/eval-set.yaml", env={"EVALS_VENV": tmp})
        self.assertEqual(done.returncode, 4)

    def test_r001_without_an_eval_set_it_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            venv = make_environment(Path(tmp))
            done = run_script(env={"EVALS_VENV": str(venv)})
        self.assertEqual(done.returncode, 4)
        self.assertNotIn("stub-python", done.stdout)


class TheFakesFiles(unittest.TestCase):
    """Platform's fakes read their schema from platform/store, which is not
    part of the installed library. A dry run is told where it is."""

    def test_r009_a_dry_run_is_told_where_platforms_store_files_are(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            venv = make_environment(Path(tmp))
            done = run_script("--dry", "eval-set.yaml", env={"EVALS_VENV": str(venv)})
        store = SCRIPT.resolve().parents[2] / "platform" / "store"
        self.assertIn(f"store-dir {store}", done.stdout)

    def test_r009_a_place_already_named_is_kept(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            venv = make_environment(Path(tmp))
            done = run_script("--dry", "eval-set.yaml",
                              env={"EVALS_VENV": str(venv), "PLATFORM_STORE_DIR": "/elsewhere"})
        self.assertIn("store-dir /elsewhere", done.stdout)

    def test_r026_a_real_run_is_told_nothing_about_the_fakes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            venv = make_environment(Path(tmp))
            done = run_script("eval-set.yaml", env={"EVALS_VENV": str(venv)})
        self.assertIn("store-dir none", done.stdout)


if __name__ == "__main__":
    unittest.main()
