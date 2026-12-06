"""The dry run (design task T-12; R-009, R-039; C005-16), as a command on
real files, on platform's fakes. No key, no network beyond this machine, no
model call.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HARNESS_DIR = Path(__file__).resolve().parents[1]
EVALS = HARNESS_DIR.parent
EXAMPLE = EVALS / "examples" / "evalset" / "example"
KEYS = ("CLOUDFLARE_GATEWAY_TOKEN", "CLOUDFLARE_API_TOKEN", "OPENROUTER_API_KEY",
        "COUNT_STORE_SECRET", "PLATFORM_GATEWAY_URL", "PLATFORM_COUNT_STORE_URL",
        "PLATFORM_ENVIRONMENT")


class DryRun(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name) / "example"
        shutil.copytree(EXAMPLE, self.project)
        self.file = self.project / "evals" / "eval-set.yaml"
        self.feature = self.project / "example" / "feature.py"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def command(self, *options: str, extra_env: dict | None = None):
        env = {k: v for k, v in os.environ.items() if k not in KEYS}
        env.pop("GITHUB_ACTIONS", None)
        env.pop("GITHUB_REF", None)
        env["PYTHONPATH"] = os.pathsep.join([str(HARNESS_DIR), str(self.project)])
        env["PLATFORM_STORE_DIR"] = str(EVALS.parent / "platform" / "store")
        env.update(extra_env or {})
        return subprocess.run(
            [sys.executable, "-m", "portfolio_evals", "run", *options, str(self.file)],
            env=env, capture_output=True, text=True, timeout=120, check=False,
        )

    def change_feature(self, old: str, new: str) -> None:
        text = self.feature.read_text()
        self.assertIn(old, text)
        self.feature.write_text(text.replace(old, new))

    def test_r039_the_guides_example_dry_runs_with_no_fault(self) -> None:
        done = self.command("--dry")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("Traceback", done.stderr)

    def test_r009_it_needs_no_key_and_says_it_measured_no_quality(self) -> None:
        done = self.command("--dry")  # every key name is taken out of the environment
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("No quality was measured", done.stdout)
        self.assertIn("4 cases", done.stdout)

    def test_r009_the_entry_point_is_called_for_every_case(self) -> None:
        log = self.project / "called.log"
        self.change_feature(
            'def _find(question):',
            f'def _find(question):\n    open({str(log)!r}, "a").write(question + "\\n")',
        )
        self.assertEqual(self.command("--dry").returncode, 0)
        asked = log.read_text()
        for question in ("Which language", "And where", "weather", "Where does"):
            self.assertIn(question, asked)

    def test_r009_r037_it_writes_no_result_file(self) -> None:
        before = sorted(p.relative_to(self.project) for p in self.project.rglob("*")
                        if "__pycache__" not in p.parts)
        self.assertEqual(self.command("--dry").returncode, 0)
        after = sorted(p.relative_to(self.project) for p in self.project.rglob("*")
                       if "__pycache__" not in p.parts)
        self.assertEqual(after, before)
        self.assertEqual(list(Path.cwd().glob("result.json")), [])

    def test_r009_a_faulty_eval_set_is_refused_as_in_a_real_run(self) -> None:
        self.file.write_text(self.file.read_text().replace("    material: synthetic\n", "", 1))
        done = self.command("--dry")
        self.assertEqual(done.returncode, 3)
        self.assertIn("material", done.stderr)

    def test_r009_an_entry_point_that_raises_ends_with_status_1_and_is_named(self) -> None:
        self.change_feature('    question = input["question"]\n',
                            '    question = input["question"]\n'
                            '    if "weather" in question:\n'
                            '        raise RuntimeError("MARKER-do-not-print")\n')
        done = self.command("--dry")
        self.assertEqual(done.returncode, 1)
        self.assertIn("weather-is-declined", done.stdout + done.stderr)
        self.assertIn("RuntimeError", done.stdout + done.stderr)
        self.assertNotIn("MARKER", done.stdout + done.stderr)
        self.assertIn("No quality was measured", done.stdout)

    def test_r009_an_output_that_does_not_meet_c005_ends_with_status_1(self) -> None:
        self.change_feature('"sources": _find(input["question"]), ', '"sources": "one", ')
        done = self.command("--dry")
        self.assertEqual(done.returncode, 1)
        self.assertIn("finds-the-storage-section", done.stdout + done.stderr)
        self.assertIn("does not meet C-005", done.stdout + done.stderr)

    def test_r009_a_wrong_answer_text_alone_is_no_fault(self) -> None:
        # The fakes' answer does not say "Go", so `contains` would fail; a dry
        # run does not score checks against canned answers.
        done = self.command("--dry")
        self.assertEqual(done.returncode, 0)
        self.assertNotIn("contains", done.stdout)

    def test_r045_a_preparation_that_fails_ends_the_dry_run_as_did_not_finish(self) -> None:
        self.change_feature('    embedded = models.embed(list(PASSAGES.values()))\n',
                            '    raise RuntimeError("MARKER-do-not-print")\n', )
        done = self.command("--dry")
        self.assertEqual(done.returncode, 2)
        self.assertIn("preparation", (done.stdout + done.stderr).lower())
        self.assertNotIn("MARKER", done.stdout + done.stderr)

    def test_r025_a_dry_run_on_main_in_ci_is_refused(self) -> None:
        log = self.project / "called.log"
        self.change_feature(
            'def _find(question):',
            f'def _find(question):\n    open({str(log)!r}, "a").write(question + "\\n")',
        )
        done = self.command("--dry", extra_env={"GITHUB_ACTIONS": "true",
                                                "GITHUB_REF": "refs/heads/main"})
        self.assertEqual(done.returncode, 4)
        self.assertIn("main", done.stderr)
        self.assertFalse(log.exists())  # nothing was run

    def test_r009_a_dry_run_on_a_pull_request_in_ci_is_allowed(self) -> None:
        done = self.command("--dry", extra_env={"GITHUB_ACTIONS": "true",
                                                "GITHUB_REF": "refs/pull/7/merge"})
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_r024_r026_without_dry_it_is_a_real_run_that_ends_before_any_call(self) -> None:
        # Every key and PLATFORM_ENVIRONMENT are taken out of the
        # environment, so a real run of the example ends as did not finish
        # before any call, never as a pass.
        log = self.project / "called.log"
        self.change_feature(
            'def _find(question):',
            f'def _find(question):\n    open({str(log)!r}, "a").write(question + "\\n")',
        )
        done = self.command()
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn("not started in development", done.stdout)
        self.assertFalse(log.exists())


if __name__ == "__main__":
    unittest.main()
