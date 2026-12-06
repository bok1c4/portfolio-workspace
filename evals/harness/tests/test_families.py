"""Tests of the list of model families (design task T-14; R-047, R-028).
Standard library only. The comparison with platform's own configuration
file is in `tests_on_fakes/test_families_platform.py`, which reads YAML.
"""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from portfolio_evals import ending, families, realrun, result
from portfolio_evals.evalset import Loaded
from tests.fake_project import entry
from tests.test_result import IDENTITY
from tests.test_runner import case, eval_set

HARNESS_DIR = Path(__file__).resolve().parents[1]
CONFIG = HARNESS_DIR.parent / "config" / "families.yaml"

CONFIGURATION = {
    "map": {
        "simple": "workers-ai/@cf/a/one", "medium": "workers-ai/@cf/b/two",
        "hard": "workers-ai/@cf/c/three", "image": "workers-ai/@cf/b/two",
        "fallback": "openrouter/d/four:free", "fallback_reads_images": False,
        "embedding": "workers-ai/@cf/e/embeds",
    },
    "allowed_models": ["workers-ai/@cf/f/judge"],
}


class TheList(unittest.TestCase):
    def test_r047_the_list_the_harness_carries_is_the_one_in_config(self) -> None:
        packaged = HARNESS_DIR / "portfolio_evals" / "families.yaml"
        self.assertEqual(packaged.read_bytes(), CONFIG.read_bytes())

    def test_r047_every_entry_is_a_provider_and_model_with_a_family(self) -> None:
        listed = families.load()
        self.assertGreater(len(listed), 0)
        for model, family in listed.items():
            self.assertRegex(model, r"^(workers-ai|openrouter)/\S+$")
            self.assertRegex(family, r"^[a-z0-9][a-z0-9-]*$")

    def test_r047_a_file_that_is_not_plainly_the_list_is_refused(self) -> None:
        good = 'families:\n  "workers-ai/@cf/a/one": "a"\n'
        self.assertEqual(families.read(good), {"workers-ai/@cf/a/one": "a"})
        self.assertEqual(families.read("# why\n\n" + good + "  # more\n"),
                         {"workers-ai/@cf/a/one": "a"})
        wrong = [
            "", '"workers-ai/@cf/a/one": "a"\n', good + good.splitlines()[1] + "\n",
            'families:\n  "workers-ai/@cf/a/one": ""\n',
            'families:\n  "other/@cf/a/one": "a"\n',
            'families:\n  workers-ai/@cf/a/one: a\n',
            'families:\n  "workers-ai/@cf/a/one": "A Maker"\n',
            good + "other:\n",
            'families:\n    "workers-ai/@cf/a/one": "a"\n',
        ]
        for text in wrong:
            with self.subTest(text=text), self.assertRaises(families.ListInvalid):
                families.read(text)


class AgainstAConfiguration(unittest.TestCase):
    def test_r047_the_models_that_can_answer_or_judge_are_the_ones_compared(self) -> None:
        self.assertEqual(families.models_named(CONFIGURATION), [
            "workers-ai/@cf/a/one", "workers-ai/@cf/b/two", "workers-ai/@cf/c/three",
            "openrouter/d/four:free", "workers-ai/@cf/f/judge"])

    def test_r047_a_model_named_there_and_missing_here_is_reported(self) -> None:
        listed = {m: "x" for m in families.models_named(CONFIGURATION)}
        self.assertEqual(families.missing(CONFIGURATION, listed), [])
        for removed in list(listed):
            with self.subTest(removed=removed):
                fewer = {m: f for m, f in listed.items() if m != removed}
                self.assertEqual(families.missing(CONFIGURATION, fewer), [removed])

    def test_r047_the_embedding_model_takes_no_part(self) -> None:
        self.assertNotIn("workers-ai/@cf/e/embeds", families.models_named(CONFIGURATION))

    def test_r047_a_configuration_that_cannot_be_read_for_its_models_is_an_error(self) -> None:
        for broken in ({}, {"map": {}}, {"map": dict(CONFIGURATION["map"])},
                       dict(CONFIGURATION, allowed_models="x"),
                       {"map": dict(CONFIGURATION["map"], hard=None), "allowed_models": []}):
            with self.subTest(broken=str(broken)[:40]), self.assertRaises(ValueError):
                families.models_named(broken)


class AResultNamesTheFamily(unittest.TestCase):
    def test_r028_r047_a_run_shows_the_family_of_a_model_the_list_knows(self) -> None:
        model, family = next(iter(families.load().items()))
        provider, _, name = model.partition("/")
        known = dict(entry.call_using(2), provider=provider, model=name)
        entry.RECEIVED.clear()
        entry.SPENDING[:] = [[known, entry.call_using(1)]]
        with tempfile.TemporaryDirectory() as tmp:
            realrun.run(Loaded(eval_set(case("a", "q?", entry_point="spend")), ()),
                        ending.Deadline(), environment="development", identity=IDENTITY,
                        folder=Path(tmp), refusals=(), out=io.StringIO(),
                        leave=lambda status: None)
            document = json.loads((Path(tmp) / result.FILE_NAME).read_text())
        answered = document["cases"][0]["answered_by"]
        self.assertEqual(answered[0], {"provider": provider, "model": name,
                                       "family": family, "fell_back": False})
        # A model the list does not know is shown without a family.
        self.assertNotIn("family", answered[1])

    def test_r047_the_family_is_looked_up_by_provider_and_model(self) -> None:
        listed = {"workers-ai/@cf/a/one": "a"}
        self.assertEqual(families.family_of(listed, "workers-ai", "@cf/a/one"), "a")
        self.assertIsNone(families.family_of(listed, "openrouter", "@cf/a/one"))
        self.assertIsNone(families.family_of(listed, "workers-ai", "@cf/a/other"))


if __name__ == "__main__":
    unittest.main()
