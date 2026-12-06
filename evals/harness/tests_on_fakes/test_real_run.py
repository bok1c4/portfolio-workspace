"""A whole run through platform's library on its fakes (R-026, R-027,
R-028): the guide's example, from its files to a result file. No key, no
network beyond this machine, no model call. The fakes' answers are canned,
so the verdict itself proves nothing here.
"""

from __future__ import annotations

import datetime
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from portfolio_platform_fakes.model_access import ModelAccessFakes

from portfolio_evals import ending, evalset_file, realrun, result, runner, schema
from portfolio_evals.status import ExitStatus

EVALS = Path(__file__).resolve().parents[2]
EXAMPLE = EVALS / "examples" / "evalset" / "example"
IDENTITY = result.Identity(
    project="example", kind="eval", commit="0123456789abcdef0123456789abcdef01234567",
    ran_at=datetime.datetime(2026, 12, 10, 10, 15, 0, tzinfo=datetime.UTC),
)


class TheExampleOnTheFakes(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)
        store = str(EVALS.parent / "platform" / "store")
        patches = (mock.patch.dict(os.environ, {"PLATFORM_STORE_DIR": store}),
                   mock.patch.object(sys, "path", [str(EXAMPLE), *sys.path]))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.addCleanup(self._tmp.cleanup)
        self.loaded = evalset_file.load(EXAMPLE / "evals" / "eval-set.yaml")
        runner.load_entry_points(self.loaded.eval_set)

    def test_r026_r027_r028_a_run_in_development_goes_through_the_library(self) -> None:
        out = io.StringIO()
        with ModelAccessFakes() as fakes:
            status = realrun.run(self.loaded, ending.Deadline(), environment="development",
                                 identity=IDENTITY, folder=self.folder, out=out)
            asked = len(fakes.gateway.asked)
        self.assertIn(status, (ExitStatus.PASSED, ExitStatus.FAILED), out.getvalue())
        document = json.loads((self.folder / result.FILE_NAME).read_text())
        self.assertEqual(schema.faults(document), [])
        self.assertEqual(len(document["cases"]), len(self.loaded.eval_set.cases))
        reported = sum(c["calls"]["text_calls"] + c["calls"]["embedding_calls"]
                       for c in document["cases"])
        # Every model the fake gateway ran is a call the feature reported:
        # nothing reached a model beside the library.
        self.assertGreater(reported, 0)
        self.assertIn("preparation_workers_ai_units", document["usage"])
        self.assertEqual(asked, reported + 1)  # and the one call of the preparation
        self.assertGreater(document["usage"]["workers_ai_units"], 0)

    def test_r026_in_production_the_fakes_see_no_request(self) -> None:
        with ModelAccessFakes() as fakes:
            status = realrun.run(self.loaded, ending.Deadline(), environment="production",
                                 identity=IDENTITY, folder=self.folder, out=io.StringIO())
            seen = _requests(fakes)
        self.assertIs(status, ExitStatus.DID_NOT_FINISH)
        self.assertEqual(seen, 0)
        document = json.loads((self.folder / result.FILE_NAME).read_text())
        self.assertEqual(document["reason"], "wrong_environment")


def _requests(fakes) -> int:
    return len(fakes.gateway.requests)


if __name__ == "__main__":
    unittest.main()
