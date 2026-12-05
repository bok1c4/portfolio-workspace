"""Tests of bin/install.sh (design task T-01; "Spelling left to the design by
C-005"). No network and nothing installed: a stub stands in for Python and
records what it is asked to do.
"""

from __future__ import annotations

import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

EVALS_DIR = Path(__file__).resolve().parents[2]
SCRIPT = EVALS_DIR / "bin" / "install.sh"
LOCK = EVALS_DIR / "harness" / "requirements.lock"

# A stub python. `-m venv DIR` makes DIR/bin/python, a copy of itself; every
# call is written to $STUB_LOG, one line each.
STUB = """#!/bin/sh
echo "$*" >> "$STUB_LOG"
if [ "$1" = "-c" ]; then exit 0; fi
if [ "$1" = "-m" ] && [ "$2" = "venv" ]; then
	mkdir -p "$3/bin"
	cp "$0" "$3/bin/python"
	chmod +x "$3/bin/python"
fi
if [ -n "${STUB_FAIL_ON:-}" ]; then
	case "$*" in *"$STUB_FAIL_ON"*) exit 1 ;; esac
fi
exit 0
"""


class InstallScript(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.stub = self.tmp / "python-stub"
        self.stub.write_text(STUB)
        self.stub.chmod(self.stub.stat().st_mode | stat.S_IXUSR)
        self.log = self.tmp / "log"
        self.venv = self.tmp / "venv"
        self.project = self.tmp / "example-project"
        self.project.mkdir()
        (self.project / "pyproject.toml").write_text("[project]\nname = 'example'\n")
        (self.project / "example.py").write_text("X = 1\n")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_script(self, *args: str, **env: str) -> subprocess.CompletedProcess:
        base = {
            "PATH": os.environ["PATH"],
            "EVALS_PYTHON": str(self.stub),
            "EVALS_VENV": str(self.venv),
            "STUB_LOG": str(self.log),
        }
        base.update(env)
        base = {k: v for k, v in base.items() if v != ""}
        return subprocess.run(
            ["sh", str(SCRIPT), *args],
            env=base,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )

    def calls(self) -> list[str]:
        return self.log.read_text().splitlines() if self.log.exists() else []

    def pip_calls(self) -> list[str]:
        return [c for c in self.calls() if c.startswith("-m pip install")]

    def test_r001_it_builds_the_environment_in_two_installs(self) -> None:
        done = self.run_script(str(self.project))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((self.venv / "bin" / "python").exists())
        self.assertEqual(len(self.pip_calls()), 2, self.calls())

    def test_r001_the_first_install_is_hash_checked_and_built_packages_only(self) -> None:
        self.run_script(str(self.project))
        first = self.pip_calls()[0]
        self.assertIn("--require-hashes", first)
        self.assertIn("--only-binary :all:", first)
        self.assertIn(f"-r {LOCK}", first)
        self.assertNotIn("--no-index", first)

    def test_r001_the_second_install_takes_the_three_folders_with_no_network(self) -> None:
        self.run_script(str(self.project))
        second = self.pip_calls()[1]
        for flag in ("--no-index", "--no-deps", "--no-build-isolation"):
            self.assertIn(flag, second)
        self.assertNotIn("-r ", second)
        for folder in ("platform-library", "harness", "project"):
            self.assertIn(f"{self.venv}/src/{folder}", second)

    def test_r001_a_projects_own_pins_are_installed_with_the_harnesss(self) -> None:
        # C005-10: a project that needs more packages keeps `requirements.lock`
        # at the root of its folder; it is installed together with the
        # harness's pins, in the same hash-checked install, so that a package
        # pinned at two versions fails the install.
        project_lock = self.project / "requirements.lock"
        project_lock.write_text("example==1.0 \\\n    --hash=sha256:" + "0" * 64 + "\n")
        done = self.run_script(str(self.project))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(len(self.pip_calls()), 2, self.calls())
        first = self.pip_calls()[0]
        self.assertIn(f"-r {LOCK}", first)
        self.assertIn(f"-r {project_lock}", first)
        self.assertIn("--require-hashes", first)
        self.assertIn("--only-binary :all:", first)

    def test_r001_the_two_files_are_compared_before_anything_is_installed(self) -> None:
        # C005-10: a project's pins are held against the harness's first.
        (self.project / "requirements.lock").write_text("example==1.0\n")
        self.run_script(str(self.project))
        calls = self.calls()
        compare = [i for i, c in enumerate(calls) if "portfolio_evals.locks" in c]
        venv = [i for i, c in enumerate(calls) if c.startswith("-m venv")]
        self.assertEqual(len(compare), 1, calls)
        self.assertLess(compare[0], venv[0])
        self.assertIn(str(LOCK), calls[compare[0]])
        self.assertIn(str(self.project / "requirements.lock"), calls[compare[0]])

    def test_r001_a_refused_comparison_installs_nothing(self) -> None:
        (self.project / "requirements.lock").write_text("example==1.0\n")
        done = self.run_script(str(self.project), STUB_FAIL_ON="portfolio_evals.locks")
        self.assertEqual(done.returncode, 4)
        self.assertEqual(self.pip_calls(), [])
        self.assertFalse(self.venv.exists())

    def test_r001_without_a_projects_file_nothing_is_compared(self) -> None:
        self.run_script(str(self.project))
        self.assertEqual([c for c in self.calls() if "portfolio_evals.locks" in c], [])

    def test_r001_a_project_without_pins_gets_only_the_harnesss(self) -> None:
        self.run_script(str(self.project))
        first = self.pip_calls()[0]
        self.assertEqual(first.count("-r "), 1)

    def test_r001_a_projects_pins_are_never_installed_without_hash_checking(self) -> None:
        (self.project / "requirements.lock").write_text("example==1.0\n")
        self.run_script(str(self.project))
        for call in self.pip_calls():
            if "requirements.lock" in call:
                self.assertIn("--require-hashes", call)
                self.assertNotIn("--no-deps", call)

    def test_r001_it_installs_from_copies_and_leaves_the_repository_alone(self) -> None:
        # A build writes into the folder it builds; the folders of this
        # repository, platform's among them, must not be written to.
        self.run_script(str(self.project))
        self.assertTrue((self.venv / "src" / "project" / "example.py").exists())
        self.assertTrue((self.venv / "src" / "harness" / "pyproject.toml").exists())
        self.assertTrue((self.venv / "src" / "platform-library" / "pyproject.toml").exists())
        second = self.pip_calls()[1]
        self.assertNotIn(str(EVALS_DIR), second)
        self.assertNotIn(str(self.project), second)

    def test_r001_without_a_project_only_the_library_and_the_harness_are_installed(self) -> None:
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        second = self.pip_calls()[1]
        self.assertNotIn("/src/project", second)

    def test_r001_a_project_that_is_not_a_package_is_refused(self) -> None:
        # C005-10: a project MUST be installable as a Python package.
        (self.project / "pyproject.toml").unlink()
        done = self.run_script(str(self.project))
        self.assertEqual(done.returncode, 4)
        self.assertEqual(self.pip_calls(), [])

    def test_r001_without_a_place_for_the_environment_nothing_happens(self) -> None:
        done = self.run_script(str(self.project), EVALS_VENV="")
        self.assertEqual(done.returncode, 4)
        self.assertIn("EVALS_VENV", done.stderr)
        self.assertEqual(self.pip_calls(), [])

    def test_r001_a_failed_install_fails_the_script(self) -> None:
        # A broken install is a failure, never a half-built environment.
        done = self.run_script(str(self.project), STUB_FAIL_ON="--require-hashes")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(len(self.pip_calls()), 1)


class TheLockFile(unittest.TestCase):
    def test_r001_every_pinned_package_has_an_exact_version_and_hashes(self) -> None:
        entries, current = [], None
        for line in LOCK.read_text().splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if not line.startswith(" "):
                current = {"line": line, "hashes": 0}
                entries.append(current)
            if "--hash=sha256:" in line:
                current["hashes"] += line.count("--hash=sha256:")
        self.assertGreater(len(entries), 0)
        for entry in entries:
            with self.subTest(package=entry["line"].split("==")[0]):
                self.assertRegex(entry["line"], r"^[A-Za-z0-9_.-]+==[^ ]+ \\$")
                self.assertGreater(entry["hashes"], 0)


if __name__ == "__main__":
    unittest.main()
