"""R-047: the harness's list of families against platform's own model
configuration, `platform/config/models.yaml`. A model platform names for a
label, for images, as the fallback or on its allowed list, and that the
list does not have, fails here. Reads YAML; no key, no network.
"""

from __future__ import annotations

import unittest
from pathlib import Path

import yaml

from portfolio_evals import families

EVALS = Path(__file__).resolve().parents[2]
PLATFORM_MODELS = EVALS.parent / "platform" / "config" / "models.yaml"


class PlatformsConfiguration(unittest.TestCase):
    def test_r047_every_model_platform_names_has_a_family(self) -> None:
        configuration = yaml.safe_load(PLATFORM_MODELS.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(families.models_named(configuration)), 4)
        self.assertEqual(
            families.missing(configuration, families.load()), [],
            "platform names a model whose maker evals/config/families.yaml does not give",
        )

    def test_r047_the_harness_reads_its_list_as_yaml_does(self) -> None:
        text = (EVALS / "config" / "families.yaml").read_text(encoding="utf-8")
        self.assertEqual(families.read(text), yaml.safe_load(text)["families"])


if __name__ == "__main__":
    unittest.main()
