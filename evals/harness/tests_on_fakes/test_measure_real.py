"""A label set read from its file, and a measurement of a judge through
platform's library on its fakes (design task T-17; R-015, R-016, R-017,
R-046). No key and no network: the fake gateway answers the judge.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml
from portfolio_platform_fakes.gateway import Step
from portfolio_platform_fakes.model_access import ModelAccessFakes

from portfolio_evals import ending, labels, labels_file, measure, result, schema
from portfolio_evals.status import ExitStatus
from tests.test_labels import label_data
from tests.test_measure import FAMILIES, IDENTITY, JUDGE

STORE = Path(__file__).resolve().parents[3] / "platform" / "store"
_STORE_DIR = mock.patch.dict(os.environ, {"PLATFORM_STORE_DIR": str(STORE)})


def setUpModule() -> None:  # noqa: N802 - unittest's name
    _STORE_DIR.start()


def tearDownModule() -> None:  # noqa: N802
    _STORE_DIR.stop()


class ALabelSetFile(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.file = Path(self._tmp.name) / "labels.yaml"

    def write(self, data) -> bytes:
        text = yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
        self.file.write_text(text, encoding="utf-8")
        return text.encode("utf-8")

    def test_r015_a_file_is_read_with_the_digest_of_its_bytes(self) -> None:
        content = self.write(label_data())
        label_set = labels_file.load(self.file)
        self.assertEqual(label_set.digest, "sha256:" + hashlib.sha256(content).hexdigest())
        self.assertEqual(len(label_set.cases), 20)

    def test_r016_r017_the_rules_hold_for_a_file(self) -> None:
        self.write(label_data(passes=18, fails=2))
        with self.assertRaises(labels.LabelSetRefused):
            labels_file.load(self.file)

    def test_r016_a_date_written_plainly_in_yaml_is_a_date(self) -> None:
        text = yaml.safe_dump(label_data(), sort_keys=False).replace("'2026-12-06'",
                                                                     "2026-12-06")
        self.file.write_text(text)
        labels_file.load(self.file)

    def test_r015_a_file_that_is_not_plain_yaml_or_has_a_key_twice_is_refused(self) -> None:
        for text in ("schema_version: 1\nschema_version: 1\n", "{not: [yaml\n",
                     "!!python/object:os.system {}\n", ""):
            with self.subTest(text=text):
                self.file.write_text(text)
                with self.assertRaises(labels.LabelSetRefused):
                    labels_file.load(self.file)
        missing = Path(self._tmp.name) / "none.yaml"
        with self.assertRaises(labels.LabelSetRefused):
            labels_file.load(missing)


class AMeasurementThroughTheLibrary(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.file = Path(self._tmp.name) / "labels.yaml"
        self.file.write_text(yaml.safe_dump(label_data(), sort_keys=False))
        self.folder = Path(self._tmp.name) / "out"

    def test_r015_r016_r046_a_judge_is_measured_and_the_label_file_is_unchanged(self) -> None:
        before = (self.file.read_bytes(), self.file.stat().st_mtime_ns)
        label_set = labels_file.load(self.file)

        def answer_as_the_owner(fakes):
            def on_request(recorded) -> None:
                if not isinstance(recorded.body, dict) or "messages" not in recorded.body:
                    return  # the library's check of its token
                shown = json.loads(recorded.body["messages"][1]["content"])
                number = int(shown["answer"].split()[1].rstrip("."))
                verdict = "pass" if number <= 10 else "fail"
                fakes.gateway.workers_ai = Step(
                    text=json.dumps({"verdict": verdict, "reason": "As labelled."}))

            return on_request

        out = io.StringIO()
        with ModelAccessFakes() as fakes:
            fakes.gateway.on_request = answer_as_the_owner(fakes)
            status = measure.run(label_set, JUDGE, ending.Deadline(),
                                 environment="development", identity=IDENTITY,
                                 folder=self.folder, families=FAMILIES, out=out)
            asked = list(fakes.gateway.asked)
        self.assertIs(status, ExitStatus.PASSED, out.getvalue())
        self.assertEqual(asked, [(JUDGE, False)] * 20)
        document = json.loads((self.folder / result.FILE_NAME).read_text())
        self.assertEqual(schema.faults(document), [])
        [agreement] = document["agreements"]
        self.assertEqual((agreement["agreed"], agreement["cases"]), (20, 20))
        self.assertEqual(agreement["label_set_digest"], label_set.digest)
        self.assertGreater(document["usage"]["workers_ai_units"], 0)
        self.assertLessEqual(document["usage"]["workers_ai_units"], 2000)
        # R-016: no file of a label set is changed by a run.
        self.assertEqual((self.file.read_bytes(), self.file.stat().st_mtime_ns), before)


if __name__ == "__main__":
    unittest.main()
