"""Tests of the judges: the list of candidates, which are verified from the
measurements published under the project `evals`, and the choice of one
for a case by family (design task T-16; R-013, R-014, R-032). Standard
library only. The list against platform's allowed list is in
`tests_on_fakes/test_judges_platform.py`, which reads YAML.
"""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from portfolio_evals import families, judges
from portfolio_evals.checks import judged

HARNESS_DIR = Path(__file__).resolve().parents[1]
EVALS = HARNESS_DIR.parent
CONFIG = EVALS / "config" / "judges.yaml"
EXAMPLES = EVALS / "contracts" / "examples" / "c-010"
MEASURED = json.loads((EXAMPLES / "result-judge-agreement.json").read_text())
UNFINISHED = json.loads((EXAMPLES / "result-measurement-did-not-finish.json").read_text())

JUDGE_B = "openrouter/example/judge"
JUDGE_A = "workers-ai/example-model"
FAMILIES = {JUDGE_A: "family-a", JUDGE_B: "family-b", "workers-ai/other-b": "family-b"}
CHECK = "supported_by_sources"
VERSION = judged.instructions(CHECK).version


def _call(model: str, kind: str = "text") -> dict:
    provider, _, name = model.partition("/")
    return {"kind": kind, "provider": provider, "model": name, "fell_back": False,
            "input_tokens": 1, "output_tokens": 1, "allowance_amount": 1.0,
            "allowance_measure": "workers_ai.unit"}


class Results:
    """A folder standing for the results root, with measurements in it."""

    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.runs = self.root / "evals" / "runs"
        self.runs.mkdir(parents=True)
        self._hour = 0

    def close(self) -> None:
        self._tmp.cleanup()

    def _next_id(self) -> tuple[str, str, str]:
        self._hour += 1
        ran_at = f"2026-12-09T{self._hour:02d}:00:00Z"
        commit = f"{self._hour:07x}" + "0" * 33
        return f"20261209T{self._hour:02d}0000Z-{commit[:7]}", ran_at, commit

    def measured(self, judge=JUDGE_B, *, check=CHECK, agreed=19, cases=20, version=VERSION,
                 labels="sha256:1111") -> str:
        run_id, ran_at, commit = self._next_id()
        document = copy.deepcopy(MEASURED)
        document.update(id=run_id, ran_at=ran_at, commit=commit,
                        verdict="passed" if agreed * 10 >= cases * 9 and cases >= 20
                        else "failed")
        provider, _, model = judge.partition("/")
        document["eval_set"]["cases"] = cases
        document["eval_set"]["digest"] = labels
        agreement = document["agreements"][0]
        agreement.update(check=check, judge={"provider": provider, "model": model},
                         cases=cases, agreed=agreed, share=round(agreed / cases, 4),
                         owner_fail_judge_pass=cases - agreed, owner_pass_judge_fail=0,
                         measured_at=ran_at, instructions_version=version,
                         label_set_digest=labels)
        (self.runs / f"{run_id}.json").write_text(json.dumps(document))
        return run_id

    def unfinished(self, judge=JUDGE_B, *, check=CHECK) -> str:
        run_id, ran_at, commit = self._next_id()
        document = copy.deepcopy(UNFINISHED)
        document.update(id=run_id, ran_at=ran_at, commit=commit)
        if "attempted" in document:
            provider, _, model = judge.partition("/")
            document["attempted"].update(check=check, judge={"provider": provider,
                                                             "model": model})
        (self.runs / f"{run_id}.json").write_text(json.dumps(document))
        return run_id


class TheList(unittest.TestCase):
    def test_r014_the_list_the_harness_carries_is_the_one_in_config(self) -> None:
        packaged = HARNESS_DIR / "portfolio_evals" / "judges.yaml"
        self.assertEqual(packaged.read_bytes(), CONFIG.read_bytes())

    def test_r014_the_first_candidate_is_the_hard_labels_model(self) -> None:
        # ADR-0004; owner, OQ-016.
        self.assertEqual(judges.load(), ("workers-ai/@cf/openai/gpt-oss-120b",))

    def test_r013_every_candidate_has_a_family(self) -> None:
        listed = families.load()
        for candidate in judges.load():
            with self.subTest(candidate=candidate):
                self.assertIn(candidate, listed)

    def test_r014_a_file_that_is_not_plainly_the_list_is_refused(self) -> None:
        good = 'judges:\n  - "workers-ai/@cf/a/one"\n'
        self.assertEqual(judges.read(good), ("workers-ai/@cf/a/one",))
        self.assertEqual(judges.read("# why\n\n" + good + '  # more\n  - "openrouter/b"\n'),
                         ("workers-ai/@cf/a/one", "openrouter/b"))
        for text in ("", "judges:\n", "judge:\n  - \"workers-ai/x\"\n",
                     'judges:\n  - workers-ai/x\n', 'judges:\n  - "elsewhere/x"\n',
                     'judges:\n    - "workers-ai/x"\n',
                     'judges:\n  - "workers-ai/x"\n  - "workers-ai/x"\n',
                     'judges:\n  - "workers-ai/x" # why\n'):
            with self.subTest(text=text), self.assertRaises(judges.ListInvalid):
                judges.read(text)


class WhoIsVerified(unittest.TestCase):
    def setUp(self) -> None:
        self.results = Results()
        self.addCleanup(self.results.close)

    def verified(self, candidates=(JUDGE_B,), checks=(CHECK,)):
        return judges.verified(self.results.root, checks, candidates)

    def test_r014_with_no_results_root_no_judge_is_verified(self) -> None:
        self.assertEqual(judges.verified(None, [CHECK], [JUDGE_B]), {})
        self.assertEqual(judges.verified(Path("/nonexistent/place"), [CHECK], [JUDGE_B]), {})

    def test_r014_r032_a_judge_measured_at_19_of_20_is_verified(self) -> None:
        run_id = self.results.measured(agreed=19)
        [verified] = self.verified()[CHECK]
        self.assertEqual(verified.judge, JUDGE_B)
        self.assertEqual(verified.check, CHECK)
        # The agreement a result shows beside every score this judge gives
        # (C010-12): the measurement's own entry and its run id.
        self.assertEqual(verified.agreement["run_id"], run_id)
        self.assertEqual(verified.agreement["agreed"], 19)
        self.assertEqual(verified.agreement["instructions_version"], VERSION)

    def test_r032_18_of_20_is_verified_and_17_of_20_is_not(self) -> None:
        self.results.measured(JUDGE_B, agreed=18)
        self.results.measured(JUDGE_A, agreed=17)
        verified = self.verified(candidates=(JUDGE_B, JUDGE_A))
        self.assertEqual([v.judge for v in verified[CHECK]], [JUDGE_B])

    def test_r032_fewer_than_20_cases_is_not_verified(self) -> None:
        self.results.measured(agreed=19, cases=19)
        self.assertEqual(self.verified(), {})

    def test_r014_a_newest_measurement_with_other_instructions_is_not_verified(self) -> None:
        self.results.measured(agreed=20)
        self.results.measured(agreed=20, version=VERSION + "-old")
        self.assertEqual(self.verified(), {})

    def test_r014_a_newest_measurement_below_the_bar_takes_the_place_of_one_above(
        self,
    ) -> None:
        self.results.measured(agreed=20)
        self.results.measured(agreed=17)
        self.assertEqual(self.verified(), {})

    def test_r014_after_a_label_set_change_the_older_agreement_counts_until_replaced(
        self,
    ) -> None:
        first = self.results.measured(agreed=19, labels="sha256:1111")
        [verified] = self.verified()[CHECK]
        self.assertEqual(verified.agreement["run_id"], first)
        second = self.results.measured(agreed=20, labels="sha256:2222")
        [verified] = self.verified()[CHECK]
        self.assertEqual(verified.agreement["run_id"], second)
        self.assertEqual(verified.agreement["label_set_digest"], "sha256:2222")

    def test_r014_an_unfinished_attempt_does_not_take_the_place_of_an_agreement(self) -> None:
        first = self.results.measured(agreed=19)
        self.results.unfinished()
        [verified] = self.verified()[CHECK]
        self.assertEqual(verified.agreement["run_id"], first)

    def test_r014_a_measurement_of_another_check_or_judge_does_not_count(self) -> None:
        self.results.measured(JUDGE_A, agreed=20)
        self.results.measured(JUDGE_B, check="states_reference_points", agreed=20)
        self.assertEqual(self.verified(), {})

    def test_r014_a_judge_that_is_not_a_candidate_is_never_verified(self) -> None:
        self.results.measured(JUDGE_A, agreed=20)
        self.assertEqual(self.verified(candidates=(JUDGE_B,)), {})

    def test_r014_verified_judges_come_in_the_order_of_the_list(self) -> None:
        self.results.measured(JUDGE_A, agreed=20)
        self.results.measured(JUDGE_B, agreed=19)
        verified = self.verified(candidates=(JUDGE_B, JUDGE_A))
        self.assertEqual([v.judge for v in verified[CHECK]], [JUDGE_B, JUDGE_A])
        verified = self.verified(candidates=(JUDGE_A, JUDGE_B))
        self.assertEqual([v.judge for v in verified[CHECK]], [JUDGE_A, JUDGE_B])

    def test_r014_a_file_that_is_no_result_verifies_nothing(self) -> None:
        # A newer measurement that cannot be read could be the one that
        # replaced this agreement, so none is trusted.
        self.results.measured(agreed=20)
        (self.results.runs / "20261210T000000Z-abcdef0.json").write_text("{not json")
        self.assertEqual(self.verified(), {})

    def test_r014_a_result_whose_name_is_not_its_id_verifies_nothing(self) -> None:
        run_id = self.results.measured(agreed=20)
        path = self.results.runs / f"{run_id}.json"
        path.rename(self.results.runs / "20261210T000000Z-abcdef0.json")
        self.assertEqual(self.verified(), {})

    def test_r014_a_result_of_another_project_or_kind_verifies_nothing(self) -> None:
        run_id = self.results.measured(agreed=20)
        path = self.results.runs / f"{run_id}.json"
        document = json.loads(path.read_text())
        path.write_text(json.dumps(dict(document, project="ask-boris")))
        self.assertEqual(self.verified(), {})

    def test_r014_the_checks_without_a_verified_judge_are_named(self) -> None:
        self.results.measured(agreed=20)
        verified = self.verified(checks=(CHECK, "states_reference_points"))
        self.assertEqual(judges.missing(verified, ["states_reference_points", CHECK]),
                         ["states_reference_points"])


class TheChoiceForACase(unittest.TestCase):
    def setUp(self) -> None:
        results = Results()
        self.addCleanup(results.close)
        results.measured(JUDGE_A, agreed=20)
        results.measured(JUDGE_B, agreed=20)
        self.verified = judges.verified(results.root, [CHECK], [JUDGE_A, JUDGE_B])

    def choose(self, *calls):
        return judges.choose(CHECK, self.verified, list(calls), FAMILIES)

    def test_r013_the_judge_is_of_another_family_than_the_model_that_answered(self) -> None:
        self.assertEqual(self.choose(_call(JUDGE_A)).judge, JUDGE_B)
        self.assertEqual(self.choose(_call("workers-ai/other-b")).judge, JUDGE_A)

    def test_r013_the_fallback_model_counts_as_a_model_that_answered(self) -> None:
        fallback = dict(_call("workers-ai/other-b"), fell_back=True)
        with self.assertRaises(judges.NoJudgeOfOtherFamily):
            self.choose(_call(JUDGE_A), fallback)

    def test_r013_an_embedding_model_answered_nothing(self) -> None:
        self.assertEqual(self.choose(_call(JUDGE_B, "embedding"), _call(JUDGE_A)).judge,
                         JUDGE_B)

    def test_r013_a_case_no_model_answered_gets_the_first_verified_judge(self) -> None:
        self.assertEqual(self.choose().judge, JUDGE_A)

    def test_r013_a_model_of_unknown_family_ends_the_choice(self) -> None:
        with self.assertRaises(judges.UnknownModelFamily):
            self.choose(_call(JUDGE_A), _call("workers-ai/not-listed"))

    def test_r013_a_check_with_no_verified_judge_has_no_choice(self) -> None:
        with self.assertRaises(judges.NoJudgeOfOtherFamily):
            judges.choose("states_reference_points", self.verified, [], FAMILIES)

    def test_r042_the_reasons_name_no_model(self) -> None:
        for error in (judges.NoJudgeOfOtherFamily(), judges.UnknownModelFamily()):
            self.assertNotIn("/", str(error))


if __name__ == "__main__":
    unittest.main()
