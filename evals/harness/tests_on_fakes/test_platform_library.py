"""The first calls through platform's library, on platform's fakes (design
task T-03; R-009, R-026; contract C-009, "Conformance").

These tests need the environment `bin/install.sh` builds. They use no key
and no network beyond this machine: the fake gateway and the fake count
store are local servers started by platform's helper.
"""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from portfolio_platform import models
from portfolio_platform_fakes.model_access import ModelAccessFakes

REPOSITORY = Path(__file__).resolve().parents[3]


def setUpModule() -> None:
    # The fake count store reads platform's schema and example limits.
    os.environ.setdefault("PLATFORM_STORE_DIR", str(REPOSITORY / "platform" / "store"))


class ThroughTheLibrary(unittest.TestCase):
    def test_r026_a_text_call_goes_through_the_library_to_the_fake_gateway(self) -> None:
        with ModelAccessFakes() as fakes:
            answer = models.generate([{"role": "user", "content": "hello"}])
            self.assertEqual(len(fakes.gateway.chat_requests()), 1)
        self.assertIn(answer.provider, ("workers-ai", "openrouter"))
        self.assertTrue(answer.model)
        self.assertIsNotNone(answer.usage.allowance_measure)

    def test_r026_the_fakes_run_as_development(self) -> None:
        with ModelAccessFakes() as fakes:
            self.assertEqual(fakes.environ()["PLATFORM_ENVIRONMENT"], "development")

    def test_r009_the_call_needs_no_real_key(self) -> None:
        # Every token the fakes use is an obviously fake string of platform's.
        with ModelAccessFakes() as fakes:
            self.assertTrue(fakes.gateway.token.startswith("fake-"))
            models.generate([{"role": "user", "content": "hello"}])

    def test_r026_an_embedding_call_goes_through_the_library(self) -> None:
        with ModelAccessFakes() as fakes:
            result = models.embed(["one text"])
            self.assertEqual(len(fakes.gateway.embed_requests()), 1)
        self.assertEqual(len(result.vectors), 1)

    def test_r022_the_librarys_refusals_are_one_family_of_errors(self) -> None:
        # C009-14: every refusal and fault is a ModelAccessError, which is
        # what the runner will let end a run (R-022).
        for error in (models.LimitReached, models.NoCapacity, models.ModelFault):
            self.assertTrue(issubclass(error, models.ModelAccessError))
        self.assertTrue(issubclass(models.InvalidCall, models.ModelFault))


if __name__ == "__main__":
    unittest.main()
