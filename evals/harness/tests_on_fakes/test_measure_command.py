"""The `measure` command (design task T-17; R-015, R-026, R-027, R-037,
R-046, R-049). In process, through platform's library on its fakes. The
candidate judge is replaced by the fakes' named model, since the fakes
allow only their own names (C009-7); no key and no network.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml
from portfolio_platform_fakes.gateway import Step
from portfolio_platform_fakes.model_access import ModelAccessFakes

from portfolio_evals import judges, result, schema
from portfolio_evals.status import ExitStatus
from tests.test_cli import run_main
from tests.test_labels import label_data
from tests.test_measure import JUDGE

COMMIT = "89abcde" + "0" * 33
STORE = Path(__file__).resolve().parents[3] / "platform" / "store"


class TheMeasureCommand(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        self.file = root / "labels.yaml"
        self.file.write_text(yaml.safe_dump(label_data(), sort_keys=False))
        self.out = root / "result"
        self.out.mkdir()
        names = [n for n in os.environ
                 if n.startswith(("EVALS_", "GITHUB_")) or n == "PLATFORM_ENVIRONMENT"]
        for patch in (mock.patch.dict(os.environ, {"PLATFORM_STORE_DIR": str(STORE)}),
                      mock.patch.object(judges, "load", return_value=(JUDGE,))):
            patch.start()
            self.addCleanup(patch.stop)
        for name in names:
            del os.environ[name]

    def on_main(self, **changes: str | None) -> dict[str, str]:
        workflow = {
            "GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/main", "GITHUB_SHA": COMMIT,
            "EVALS_PROJECT": "evals", "EVALS_KIND": "judge_agreement",
            "EVALS_RAN_AT": "2026-12-09T09:00:00Z", "EVALS_RESULT_DIR": str(self.out),
        }
        for name, value in changes.items():
            if value is None:
                workflow.pop(name)
            else:
                workflow[name] = value
        return workflow

    def measure(self, workflow: dict[str, str], environment: str = "development"):
        with ModelAccessFakes() as fakes, mock.patch.dict(
                os.environ, dict(workflow, PLATFORM_ENVIRONMENT=environment)):
            fakes.gateway.workers_ai = Step(text=json.dumps({"verdict": "pass",
                                                             "reason": "Supported."}))
            status, out, err = run_main("measure", str(self.file), "--judge", JUDGE)
            self.asked = len(fakes.gateway.asked)
        return status, out, err

    def written(self) -> dict:
        document = json.loads((self.out / result.FILE_NAME).read_text())
        self.assertEqual(schema.faults(document), [])
        return document

    def test_r015_r037_off_main_it_measures_and_writes_nothing(self) -> None:
        status, out, err = self.measure({"GITHUB_ACTIONS": "", "GITHUB_REF": ""})
        # The judge passed every case; the owner failed ten: 10 of 20.
        self.assertEqual(status, ExitStatus.FAILED.value, err)
        self.assertIn("10 of 20", out)
        self.assertEqual(self.asked, 20)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_r015_r027_r049_on_main_it_leaves_a_measurement_of_evals(self) -> None:
        status, out, err = self.measure(self.on_main())
        self.assertEqual(status, ExitStatus.FAILED.value, err)
        document = self.written()
        self.assertEqual((document["project"], document["kind"], document["commit"]),
                         ("evals", "judge_agreement", COMMIT))
        self.assertEqual(document["agreements"][0]["agreed"], 10)

    def test_r049_on_main_only_a_measurement_of_evals_is_made(self) -> None:
        for name, value in (("EVALS_PROJECT", "ask-boris"), ("EVALS_KIND", "eval"),
                            ("EVALS_KIND", None), ("GITHUB_SHA", "abc")):
            with self.subTest(name=name, value=value):
                status, out, err = self.measure(self.on_main(**{name: value}))
                self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)
                self.assertIn(name, err)
                self.assertEqual(self.asked, 0)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_r017_r027_a_refused_label_set_ends_3_and_on_main_leaves_a_result(self) -> None:
        self.file.write_text(yaml.safe_dump(label_data(passes=18, fails=2), sort_keys=False))
        status, out, err = self.measure(self.on_main())
        self.assertEqual(status, ExitStatus.REFUSED.value)
        self.assertIn("label set is refused", err)
        self.assertEqual(self.asked, 0)
        document = self.written()
        self.assertEqual(document["verdict"], "did_not_finish")
        self.assertEqual(document["reason"], "invalid_eval_set")

    def test_r026_outside_development_it_ends_before_any_call(self) -> None:
        status, out, err = self.measure(self.on_main(), environment="production")
        self.assertEqual(status, ExitStatus.DID_NOT_FINISH.value)
        self.assertEqual(self.asked, 0)
        self.assertEqual(self.written()["reason"], "wrong_environment")


if __name__ == "__main__":
    unittest.main()
