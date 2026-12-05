"""Real installs with a project's own `requirements.lock` (C005-10; design
task T-01). They run `bin/install.sh` for real, so they download the pinned
packages; they belong to the second stage of `bin/test.sh`. No key is used.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EVALS_DIR = Path(__file__).resolve().parents[2]
SCRIPT = EVALS_DIR / "bin" / "install.sh"
LOCK = EVALS_DIR / "harness" / "requirements.lock"


def pinned(name: str) -> tuple[str, str]:
    """The version of `name` in the harness's lock, and its whole entry."""
    found = re.search(
        rf"^{re.escape(name)}==(\S+) \\\n(?:    --hash=sha256:[0-9a-f]{{64}}(?: \\)?\n)+",
        LOCK.read_text(),
        re.MULTILINE,
    )
    assert found, name
    return found.group(1), found.group(0)


class AProjectsOwnPins(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.project = self.tmp / "example-project"
        self.project.mkdir()
        (self.project / "pyproject.toml").write_text(
            '[build-system]\nrequires = ["setuptools>=68"]\n'
            'build-backend = "setuptools.build_meta"\n\n'
            '[project]\nname = "example-project"\nversion = "0.0.1"\n\n'
            "[tool.setuptools]\npy-modules = []\n"
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def install(self) -> subprocess.CompletedProcess:
        env = {
            "PATH": os.environ["PATH"],
            "EVALS_VENV": str(self.tmp / "venv"),
            "EVALS_PYTHON": sys.executable,
        }
        return subprocess.run(
            ["sh", str(SCRIPT), str(self.project)],
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )

    def test_r001_a_package_pinned_at_two_versions_is_refused_for_the_versions(self) -> None:
        # C005-10: for a package in both files the version must be the same.
        # The harness pins idna at one version; the project asks for another.
        # The project's hash is one the harness's file lists, so the only
        # thing wrong is the version, and the message has to say so.
        version, entry = pinned("idna")
        other = "3.19" if version != "3.19" else "3.18"
        a_listed_hash = re.search(r"sha256:([0-9a-f]{64})", entry).group(1)
        (self.project / "requirements.lock").write_text(
            f"idna=={other} \\\n    --hash=sha256:{a_listed_hash}\n"
        )
        done = self.install()
        self.assertEqual(done.returncode, 4)
        self.assertIn(f"idna is pinned at {version} by the harness", done.stderr)
        self.assertIn(f"at {other} by the project", done.stderr)
        self.assertFalse((self.tmp / "venv").exists(), "an environment was built")

    def test_r001_a_hash_the_harness_does_not_list_is_refused_before_installing(self) -> None:
        # C005-10. Without the comparison the installer would check only the
        # harness's hashes and ignore this entry without a word.
        version, _ = pinned("idna")
        (self.project / "requirements.lock").write_text(
            f"idna=={version} \\\n    --hash=sha256:{'0' * 64}\n"
        )
        done = self.install()
        self.assertEqual(done.returncode, 4)
        self.assertIn("idna", done.stderr)
        self.assertFalse((self.tmp / "venv").exists(), "an environment was built")

    def test_r001_a_package_only_the_project_lists_is_installed_from_its_file(self) -> None:
        # A real package the harness's lock does not hold, with a hash that
        # matches nothing: the comparison lets it through as the project's
        # own, and the installer then checks its hash and refuses it.
        (self.project / "requirements.lock").write_text(
            f"iniconfig==2.0.0 \\\n    --hash=sha256:{'0' * 64}\n"
        )
        done = self.install()
        self.assertNotEqual(done.returncode, 0)
        self.assertNotIn("is pinned", done.stderr)
        self.assertFalse((self.tmp / "venv" / "src").exists())

    def test_r001_a_project_repeating_a_pin_exactly_installs(self) -> None:
        # A project's file may repeat a package the harness pins, at the same
        # version with the same hashes, for example because the same file
        # builds its service.
        _, entry = pinned("idna")
        (self.project / "requirements.lock").write_text(entry)
        done = self.install()
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        self.assertTrue((self.tmp / "venv" / "src" / "project").exists())


if __name__ == "__main__":
    unittest.main()
