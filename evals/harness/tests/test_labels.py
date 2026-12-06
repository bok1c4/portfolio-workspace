"""Tests of the label set rules (design task T-17; R-016, R-017; C005-18).
Standard library only: the rules are applied to plain data here. Reading the
file, which is YAML, is in `tests_on_fakes/test_measure_real.py`.
"""

from __future__ import annotations

import copy
import datetime
import unittest

from portfolio_evals import labels

DIGEST = "sha256:" + "0" * 64


def label(score: str = "pass") -> dict:
    return {"score": score, "labelled_by": "owner", "given": "in chat", "on": "2026-12-06"}


def labelled_case(number: int, score: str, check: str = "supported_by_sources") -> dict:
    shown: dict = {"input": {"question": f"Question {number}?"}, "answer": f"Answer {number}."}
    if check == "supported_by_sources":
        shown["passages"] = [f"Passage {number}."]
    else:
        shown["reference_points"] = [f"Point {number}."]
    return {"id": f"label-{number:02d}", "material": "synthetic", "shown": shown,
            "label": label(score)}


def label_data(passes: int = 10, fails: int = 10, check: str = "supported_by_sources") -> dict:
    scores = ["pass"] * passes + ["fail"] * fails
    return {"schema_version": 1, "check": check,
            "cases": [labelled_case(n, s, check) for n, s in enumerate(scores, start=1)]}


def refused(data: object) -> list[str]:
    with unittest.TestCase().assertRaises(labels.LabelSetRefused) as raised:
        labels.check(data, DIGEST)
    return raised.exception.faults


class AGoodLabelSet(unittest.TestCase):
    def test_r015_a_label_set_gives_its_check_digest_and_cases(self) -> None:
        label_set = labels.check(label_data(), DIGEST)
        self.assertEqual(label_set.check, "supported_by_sources")
        self.assertEqual(label_set.digest, DIGEST)
        self.assertEqual(len(label_set.cases), 20)
        first = label_set.cases[0]
        self.assertEqual(first.id, "label-01")
        self.assertEqual(first.material, "synthetic")
        self.assertEqual(first.shown, {"input": {"question": "Question 1?"},
                                       "answer": "Answer 1.", "passages": ["Passage 1."]})
        self.assertIs(first.owner_passed, True)
        self.assertIs(label_set.cases[-1].owner_passed, False)

    def test_r015_both_judged_checks_have_label_sets(self) -> None:
        label_set = labels.check(label_data(check="states_reference_points"), DIGEST)
        self.assertEqual(set(label_set.cases[0].shown), {"input", "answer", "reference_points"})

    def test_r016_a_date_read_from_yaml_is_accepted(self) -> None:
        data = label_data()
        for case in data["cases"]:
            case["label"]["on"] = datetime.date(2026, 12, 6)
        labels.check(data, DIGEST)


class LabelsComeOnlyFromTheOwner(unittest.TestCase):
    def test_r016_a_label_with_no_record_of_who_or_when_is_refused(self) -> None:
        for field in ("labelled_by", "on", "given"):
            with self.subTest(missing=field):
                data = label_data()
                del data["cases"][3]["label"][field]
                faults = refused(data)
                self.assertTrue(any("label-04" in f for f in faults), faults)

    def test_r016_a_label_set_by_anyone_but_the_owner_is_refused(self) -> None:
        for who in ("Owner", "model", "session", "", None):
            with self.subTest(who=who):
                data = label_data()
                data["cases"][0]["label"]["labelled_by"] = who
                refused(data)

    def test_r016_a_date_that_is_not_a_date_is_refused(self) -> None:
        for on in ("today", "2026-13-01", "06.12.2026", "", 20261206, None):
            with self.subTest(on=on):
                data = label_data()
                data["cases"][0]["label"]["on"] = on
                refused(data)

    def test_r016_a_case_with_no_label_or_a_score_that_is_not_pass_or_fail_is_refused(
        self,
    ) -> None:
        for score in ("", "PASS", "passed", True, None):
            with self.subTest(score=score):
                data = label_data()
                data["cases"][0]["label"]["score"] = score
                refused(data)
        data = label_data()
        del data["cases"][0]["label"]
        refused(data)


class ALabelSetThatCanShowACarelessJudge(unittest.TestCase):
    def test_r017_19_cases_are_refused(self) -> None:
        faults = refused(label_data(passes=10, fails=9))
        self.assertTrue(any("20" in f for f in faults), faults)

    def test_r017_20_cases_with_18_passes_are_refused(self) -> None:
        refused(label_data(passes=18, fails=2))
        refused(label_data(passes=2, fails=18))

    def test_r017_a_quarter_of_passes_or_of_fails_is_enough(self) -> None:
        labels.check(label_data(passes=15, fails=5), DIGEST)
        labels.check(label_data(passes=5, fails=15), DIGEST)
        refused(label_data(passes=16, fails=5))  # 5 of 21 is under a quarter


class TheFormOfALabelSet(unittest.TestCase):
    def test_r015_a_set_not_in_its_form_is_refused(self) -> None:
        def changed(change) -> dict:
            data = label_data()
            change(data)
            return data

        broken = {
            "not a mapping": [],
            "no schema version": changed(lambda d: d.pop("schema_version")),
            "another schema version": changed(lambda d: d.update(schema_version=2)),
            "a fixed check": changed(lambda d: d.update(check="outcome_is")),
            "an unknown check": changed(lambda d: d.update(check="kindness")),
            "a key of its own": changed(lambda d: d.update(note="x")),
            "no cases": changed(lambda d: d.update(cases=[])),
            "an id twice": changed(lambda d: d["cases"][1].update(id="label-01")),
            "an id not in its form": changed(lambda d: d["cases"][0].update(id="../x")),
            "unknown material": changed(lambda d: d["cases"][0].update(material="client")),
            "a key of a case's own": changed(lambda d: d["cases"][0].update(extra=1)),
            "a key of a label's own": changed(lambda d: d["cases"][0]["label"].update(by=1)),
            "shown without the passages": changed(
                lambda d: d["cases"][0]["shown"].pop("passages")),
            "shown with reference points": changed(
                lambda d: d["cases"][0]["shown"].update(reference_points=["x"])),
            "an answer that is not text": changed(
                lambda d: d["cases"][0]["shown"].update(answer=5)),
            "an input that is not a mapping": changed(
                lambda d: d["cases"][0]["shown"].update(input="q")),
            "passages that are not texts": changed(
                lambda d: d["cases"][0]["shown"].update(passages=[1])),
        }
        for name, data in broken.items():
            with self.subTest(name=name):
                refused(data)

    def test_r015_no_reference_points_is_refused(self) -> None:
        data = label_data(check="states_reference_points")
        data["cases"][0]["shown"]["reference_points"] = []
        refused(data)

    def test_r016_checking_a_label_set_never_changes_it(self) -> None:
        data = label_data()
        before = copy.deepcopy(data)
        labels.check(data, DIGEST)
        self.assertEqual(data, before)

    def test_r042_a_fault_never_repeats_a_value_of_the_file(self) -> None:
        data = label_data()
        data["cases"][0]["label"]["labelled_by"] = "MARKER-value"
        data["cases"][1]["material"] = "MARKER-value"
        self.assertFalse(any("MARKER" in f for f in refused(data)))


if __name__ == "__main__":
    unittest.main()
