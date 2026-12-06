"""R-014: the harness's candidate judges against platform's own model
configuration, `platform/config/models.yaml`. A judge is named in its call
(C009-7), and the library refuses a name that is not on the allowed list,
so a candidate missing from the list could never be measured or used.
How a consumer may learn the list at run time is asked of platform
(P-011 (a)); until then this test compares the two files. Reads YAML; no
key, no network.
"""

from __future__ import annotations

import unittest
from pathlib import Path

import yaml

from portfolio_evals import judges

EVALS = Path(__file__).resolve().parents[2]
PLATFORM_MODELS = EVALS.parent / "platform" / "config" / "models.yaml"
# The candidate P-011 asks platform to put on its allowed list (ADR-0004).
# It may be missing until platform does; no other candidate may.
ASKED_OF_PLATFORM = frozenset({"workers-ai/@cf/openai/gpt-oss-120b"})


class PlatformsAllowedList(unittest.TestCase):
    def test_r014_every_candidate_is_on_the_allowed_list_or_asked_for(self) -> None:
        configuration = yaml.safe_load(PLATFORM_MODELS.read_text(encoding="utf-8"))
        allowed = set(configuration.get("allowed_models") or [])
        missing = set(judges.load()) - allowed
        self.assertLessEqual(
            missing, ASKED_OF_PLATFORM,
            "a candidate judge in evals/config/judges.yaml is not on platform's allowed list",
        )

    def test_r014_the_harness_reads_its_list_as_yaml_does(self) -> None:
        text = (EVALS / "config" / "judges.yaml").read_text(encoding="utf-8")
        self.assertEqual(list(judges.read(text)), yaml.safe_load(text)["judges"])


if __name__ == "__main__":
    unittest.main()
