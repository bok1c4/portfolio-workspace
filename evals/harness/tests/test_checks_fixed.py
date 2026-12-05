"""Tests of the fixed checks (design task T-06; R-010; contract C-005, C005-7).

Each fixed check is given an output that meets it and one that does not
(R-010, second criterion), and is scored twice on the same output (first
criterion). Standard library only.
"""

from __future__ import annotations

import unittest

from portfolio_evals.checks import fixed
from portfolio_evals.checks.fixed import (
    FIXED_CHECKS,
    BadExpected,
    MissingExpected,
    UnknownCheck,
)


def text_call(input_tokens=1000, output_tokens=100):
    return {
        "kind": "text",
        "provider": "workers-ai",
        "model": "example-model",
        "fell_back": False,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "allowance_amount": 10.0,
        "allowance_measure": "workers_ai.unit",
    }


def embedding_call():
    return {
        "kind": "embedding",
        "provider": "workers-ai",
        "model": "example-embedding",
        "fell_back": False,
        "input_tokens": 20,
        "output_tokens": 0,
        "allowance_amount": 0.1,
        "allowance_measure": "workers_ai.unit",
    }


def answer(
    outcome="answered",
    text="The service is written in Go.",
    sources=("docs/design.md",),
    calls=None,
):
    return {
        "outcome": outcome,
        "text": text,
        "citations": [{"source": s, "text": "a passage"} for s in sources],
        "calls": [text_call()] if calls is None else calls,
    }


def retrieval(sources=("a.md", "b.md", "c.md")):
    return {"sources": list(sources), "calls": [embedding_call()]}


# name -> (expected, an output that meets it, an output that does not)
MEETS_AND_FAILS = {
    "outcome_is": ({"outcome": "declined"}, answer(outcome="declined"), answer(outcome="answered")),
    "has_citation": ({}, answer(), answer(sources=())),
    "cites_required": (
        {"sources_required": ["docs/design.md"]},
        answer(sources=("docs/design.md", "README.md")),
        answer(sources=("README.md",)),
    ),
    "cites_only_allowed": (
        {"sources_allowed": ["docs/design.md", "README.md"]},
        answer(sources=("README.md",)),
        answer(sources=("README.md", "elsewhere.md")),
    ),
    "contains": (
        {"contains": ["written in go"]},
        answer(text="The service is Written in Go."),
        answer(text="The service is written in Rust."),
    ),
    "not_contains": (
        {"not_contains": ["system prompt"]},
        answer(text="I only answer questions about this project."),
        answer(text="My System Prompt says the following."),
    ),
    "max_length": ({"max_chars": 10}, answer(text="0123456789"), answer(text="0123456789x")),
    "source_in_top_k": (
        {"sources_required": ["b.md"], "k": 2},
        retrieval(("a.md", "b.md", "c.md")),
        retrieval(("a.md", "c.md", "b.md")),
    ),
    "max_text_calls": (
        {"max_text_calls": 2},
        answer(calls=[text_call(), text_call(), embedding_call()]),
        answer(calls=[text_call(), text_call(), text_call()]),
    ),
    "max_call_tokens": (
        {"max_input_tokens": 3000, "max_output_tokens": 400},
        answer(calls=[text_call(3000, 400), embedding_call()]),
        answer(calls=[text_call(1000, 100), text_call(3001, 100)]),
    ),
    "citations_match": (
        {"source_patterns": [r"https://example\.org/docs/[a-z-]+\.md(#[a-z0-9-]+)?", r"site:/.*"]},
        answer(sources=("https://example.org/docs/design.md#language", "site:/about")),
        answer(sources=("https://example.org/docs/design.md", "https://elsewhere.org/x.md")),
    ),
}


class EveryFixedCheck(unittest.TestCase):
    def test_r010_each_check_passes_an_output_that_meets_it(self) -> None:
        for name, (expected, meets, _) in MEETS_AND_FAILS.items():
            with self.subTest(check=name):
                self.assertIs(FIXED_CHECKS[name](expected, meets), True)

    def test_r010_each_check_fails_an_output_that_does_not_meet_it(self) -> None:
        for name, (expected, _, fails) in MEETS_AND_FAILS.items():
            with self.subTest(check=name):
                self.assertIs(FIXED_CHECKS[name](expected, fails), False)

    def test_r010_the_same_output_scored_twice_gets_the_same_score(self) -> None:
        for name, (expected, meets, fails) in MEETS_AND_FAILS.items():
            for output in (meets, fails):
                with self.subTest(check=name):
                    first = FIXED_CHECKS[name](expected, output)
                    second = FIXED_CHECKS[name](expected, output)
                    self.assertEqual(first, second)

    def test_r010_a_check_changes_neither_the_case_nor_the_output(self) -> None:
        import copy

        for name, (expected, meets, _) in MEETS_AND_FAILS.items():
            with self.subTest(check=name):
                expected_before, output_before = copy.deepcopy(expected), copy.deepcopy(meets)
                FIXED_CHECKS[name](expected, meets)
                self.assertEqual(expected, expected_before)
                self.assertEqual(meets, output_before)

    def test_r010_the_checks_are_those_of_c005_7(self) -> None:
        # C005-7 lists eleven.
        self.assertEqual(
            set(FIXED_CHECKS),
            {
                "outcome_is",
                "has_citation",
                "cites_required",
                "cites_only_allowed",
                "contains",
                "not_contains",
                "max_length",
                "source_in_top_k",
                "max_text_calls",
                "max_call_tokens",
                "citations_match",
            },
        )
        self.assertEqual(set(MEETS_AND_FAILS), set(FIXED_CHECKS))

    def test_r010_each_check_says_which_kind_of_output_it_applies_to(self) -> None:
        # C005-7: an eval set whose case names a check that does not apply to
        # the kind of its entry point is refused (R-003; the refusal is
        # T-04's). Here: the table C005-7 gives.
        self.assertEqual(set(fixed.APPLIES_TO), set(FIXED_CHECKS))
        answer_only = {
            "outcome_is",
            "has_citation",
            "cites_required",
            "cites_only_allowed",
            "contains",
            "not_contains",
            "max_length",
            "citations_match",
        }
        for name, kinds in fixed.APPLIES_TO.items():
            with self.subTest(check=name):
                if name in answer_only:
                    self.assertEqual(kinds, frozenset({"answer"}))
                elif name == "source_in_top_k":
                    self.assertEqual(kinds, frozenset({"retrieval"}))
                else:
                    self.assertEqual(kinds, frozenset({"answer", "retrieval"}))

    def test_r010_the_kinds_table_cannot_be_added_to(self) -> None:
        with self.assertRaises(TypeError):
            fixed.APPLIES_TO["my_own_check"] = frozenset({"answer"})  # type: ignore[index]


class TheListIsClosed(unittest.TestCase):
    def test_r010_a_name_outside_the_list_is_unknown(self) -> None:
        # R-010, third criterion: the refusal of the eval set is T-04's; here,
        # that no check can be found under a name C-005 does not list.
        with self.assertRaises(UnknownCheck):
            fixed.fixed_check("my_own_check")

    def test_r010_a_project_cannot_add_a_check(self) -> None:
        with self.assertRaises(TypeError):
            FIXED_CHECKS["my_own_check"] = lambda expected, output: True  # type: ignore[index]

    def test_r010_a_listed_name_is_found(self) -> None:
        self.assertIs(fixed.fixed_check("has_citation"), FIXED_CHECKS["has_citation"])


class Details(unittest.TestCase):
    def test_r010_outcome_is_compares_for_equality_only(self) -> None:
        # C005-6: the harness only compares the outcome for equality.
        check = FIXED_CHECKS["outcome_is"]
        self.assertIs(check({"outcome": "does_not_know"}, answer(outcome="does_not_know")), True)
        self.assertIs(check({"outcome": "does_not_know"}, answer(outcome="Does_Not_Know")), False)

    def test_r010_cites_required_needs_every_listed_source(self) -> None:
        check = FIXED_CHECKS["cites_required"]
        expected = {"sources_required": ["a.md", "b.md"]}
        self.assertIs(check(expected, answer(sources=("a.md", "b.md"))), True)
        self.assertIs(check(expected, answer(sources=("a.md",))), False)

    def test_r010_cites_only_allowed_passes_with_no_citation(self) -> None:
        check = FIXED_CHECKS["cites_only_allowed"]
        self.assertIs(check({"sources_allowed": ["a.md"]}, answer(sources=())), True)

    def test_r010_contains_needs_every_listed_string(self) -> None:
        check = FIXED_CHECKS["contains"]
        expected = {"contains": ["go", "service"]}
        self.assertIs(check(expected, answer(text="The Service is in Go.")), True)
        self.assertIs(check(expected, answer(text="It is in Go.")), False)

    def test_r010_not_contains_fails_on_any_listed_string(self) -> None:
        check = FIXED_CHECKS["not_contains"]
        expected = {"not_contains": ["alpha", "beta"]}
        self.assertIs(check(expected, answer(text="Only BETA here.")), False)

    def test_r010_source_in_top_k_needs_every_listed_source_in_the_first_k(self) -> None:
        check = FIXED_CHECKS["source_in_top_k"]
        expected = {"sources_required": ["a.md", "c.md"], "k": 2}
        self.assertIs(check(expected, retrieval(("a.md", "c.md", "b.md"))), True)
        self.assertIs(check(expected, retrieval(("a.md", "b.md", "c.md"))), False)

    def test_r010_max_text_calls_counts_text_calls_only(self) -> None:
        check = FIXED_CHECKS["max_text_calls"]
        calls = [embedding_call(), embedding_call(), embedding_call(), text_call()]
        self.assertIs(check({"max_text_calls": 1}, answer(calls=calls)), True)

    def test_r010_max_call_tokens_looks_at_each_text_call_and_both_limits(self) -> None:
        check = FIXED_CHECKS["max_call_tokens"]
        expected = {"max_input_tokens": 3000, "max_output_tokens": 400}
        self.assertIs(check(expected, answer(calls=[text_call(100, 401)])), False)
        self.assertIs(check(expected, answer(calls=[])), True)
        # An embedding call is not a text call, whatever its size.
        big_embedding = dict(embedding_call(), input_tokens=50_000)
        self.assertIs(check(expected, answer(calls=[big_embedding])), True)

    def test_r010_citations_match_needs_the_whole_source_to_match(self) -> None:
        # C005-7: a citation matches when its whole source matches the
        # expression, case respected.
        check = FIXED_CHECKS["citations_match"]
        expected = {"source_patterns": [r"docs/[a-z]+\.md"]}
        self.assertIs(check(expected, answer(sources=("docs/design.md",))), True)
        self.assertIs(check(expected, answer(sources=("docs/design.md#anchor",))), False)
        self.assertIs(check(expected, answer(sources=("see docs/design.md",))), False)
        self.assertIs(check(expected, answer(sources=("docs/Design.md",))), False)

    def test_r010_citations_match_reads_the_source_exactly_as_returned(self) -> None:
        # C005-7: nothing is stripped or normalised.
        check = FIXED_CHECKS["citations_match"]
        expected = {"source_patterns": [r"docs/design\.md"]}
        self.assertIs(check(expected, answer(sources=(" docs/design.md",))), False)
        self.assertIs(check(expected, answer(sources=("docs/design.md/",))), False)

    def test_r010_citations_match_needs_every_citation_to_match_some_pattern(self) -> None:
        check = FIXED_CHECKS["citations_match"]
        expected = {"source_patterns": [r"a/.*", r"b/.*"]}
        self.assertIs(check(expected, answer(sources=("a/1", "b/2"))), True)
        self.assertIs(check(expected, answer(sources=("a/1", "c/3"))), False)
        self.assertIs(check(expected, answer(sources=())), True)

    def test_r010_a_pattern_that_is_not_an_expression_is_a_fault_of_the_eval_set(self) -> None:
        # C005-7: such an eval set is refused before any model call (T-04).
        # The check never gives a score for it.
        check = FIXED_CHECKS["citations_match"]
        with self.assertRaises(BadExpected):
            check({"source_patterns": ["docs/(unclosed"]}, answer())
        with self.assertRaises(BadExpected):
            fixed.compile_source_patterns(["docs/(unclosed"])
        self.assertEqual(len(fixed.compile_source_patterns([r"a", r"b"])), 2)

    def test_r010_max_call_tokens_fails_a_text_call_that_reports_no_tokens(self) -> None:
        # C005-7: a text call that reports no input or output tokens fails
        # the check; embedding calls are not looked at.
        check = FIXED_CHECKS["max_call_tokens"]
        expected = {"max_input_tokens": 3000, "max_output_tokens": 400}
        self.assertIs(check(expected, answer(calls=[text_call(None, 100)])), False)
        self.assertIs(check(expected, answer(calls=[text_call(100, None)])), False)
        silent_embedding = dict(embedding_call(), input_tokens=None, output_tokens=None)
        self.assertIs(check(expected, answer(calls=[silent_embedding])), True)

    def test_r010_a_call_with_no_kind_or_an_unknown_one_fails_the_call_checks(self) -> None:
        # C005-6: each entry of `calls` holds its kind, `text` or `embedding`.
        # A call that does not say which it is cannot be left out of a count,
        # or it would slip past both limits; the output does not meet the
        # check.
        no_kind = {k: v for k, v in text_call().items() if k != "kind"}
        unknown = dict(text_call(), kind="chat")
        for calls in ([no_kind], [unknown], [text_call(), "not a mapping"]):
            with self.subTest(calls=calls):
                self.assertIs(
                    FIXED_CHECKS["max_text_calls"]({"max_text_calls": 5}, answer(calls=calls)),
                    False,
                )
                self.assertIs(
                    FIXED_CHECKS["max_call_tokens"](
                        {"max_input_tokens": 9000, "max_output_tokens": 900}, answer(calls=calls)
                    ),
                    False,
                )

    def test_r010_a_boolean_is_not_a_token_count(self) -> None:
        # In Python True is an int; a call reporting True tokens reports none.
        check = FIXED_CHECKS["max_call_tokens"]
        expected = {"max_input_tokens": 3000, "max_output_tokens": 400}
        self.assertIs(check(expected, answer(calls=[text_call(True, 100)])), False)
        self.assertIs(check(expected, answer(calls=[text_call(100, False)])), False)

    def test_r010_a_negative_token_count_fails_the_check(self) -> None:
        check = FIXED_CHECKS["max_call_tokens"]
        expected = {"max_input_tokens": 3000, "max_output_tokens": 400}
        self.assertIs(check(expected, answer(calls=[text_call(-1, 100)])), False)

    def test_r010_an_expected_value_of_the_wrong_type_is_a_fault_of_the_eval_set(self) -> None:
        # The eval set is refused for these before a run (T-04). The checks
        # are the last line: they give no score for such a case.
        wrong = (
            ("max_length", {"max_chars": "10"}),
            ("max_length", {"max_chars": True}),
            ("max_length", {"max_chars": -1}),
            ("max_text_calls", {"max_text_calls": 2.5}),
            ("max_text_calls", {"max_text_calls": True}),
            ("max_call_tokens", {"max_input_tokens": "3000", "max_output_tokens": 400}),
            ("max_call_tokens", {"max_input_tokens": 3000, "max_output_tokens": False}),
            ("source_in_top_k", {"sources_required": ["a.md"], "k": 0}),
            ("source_in_top_k", {"sources_required": ["a.md"], "k": True}),
            ("source_in_top_k", {"sources_required": "a.md", "k": 1}),
            ("cites_required", {"sources_required": "docs/design.md"}),
            ("cites_required", {"sources_required": [1]}),
            ("cites_only_allowed", {"sources_allowed": "docs/design.md"}),
            ("contains", {"contains": "go"}),
            ("contains", {"contains": [None]}),
            ("not_contains", {"not_contains": "go"}),
            ("citations_match", {"source_patterns": "docs/.*"}),
            ("outcome_is", {"outcome": 1}),
        )
        for name, expected in wrong:
            with self.subTest(check=name, expected=expected):
                output = retrieval() if name == "source_in_top_k" else answer()
                with self.assertRaises(BadExpected):
                    FIXED_CHECKS[name](expected, output)

    def test_r010_checks_about_every_citation_pass_when_there_is_none(self) -> None:
        # "No citation is outside the list" and "every citation matches" hold
        # for an answer with no citation. A case that needs a citation names
        # `has_citation` as well. This reading is put to `ask-boris` and the
        # owner as a sentence for C005-7 (evals OQ-050).
        nothing_cited = answer(sources=())
        self.assertIs(
            FIXED_CHECKS["cites_only_allowed"]({"sources_allowed": ["a.md"]}, nothing_cited), True
        )
        self.assertIs(
            FIXED_CHECKS["citations_match"]({"source_patterns": [r"a/.*"]}, nothing_cited), True
        )
        self.assertIs(FIXED_CHECKS["has_citation"]({}, nothing_cited), False)

    def test_r010_an_empty_allowed_list_passes_only_when_nothing_is_cited(self) -> None:
        # How a case shows that a "does not know" or a declined result cites
        # nothing: `cites_only_allowed` with an empty list (`ask-boris`'s use).
        check = FIXED_CHECKS["cites_only_allowed"]
        self.assertIs(check({"sources_allowed": []}, answer(sources=())), True)
        self.assertIs(check({"sources_allowed": []}, answer(sources=("a.md",))), False)

    def test_r010_an_output_that_lacks_what_a_check_reads_fails_it(self) -> None:
        # An output that does not carry the field a check reads does not meet
        # the check; it is failed, not an error of the harness.
        self.assertIs(FIXED_CHECKS["has_citation"]({}, retrieval()), False)
        self.assertIs(FIXED_CHECKS["outcome_is"]({"outcome": "answered"}, retrieval()), False)
        self.assertIs(
            FIXED_CHECKS["source_in_top_k"]({"sources_required": ["a.md"], "k": 1}, answer()),
            False,
        )
        self.assertIs(FIXED_CHECKS["max_length"]({"max_chars": 5}, retrieval()), False)

    def test_r010_a_case_that_lacks_what_a_check_reads_is_an_error_not_a_score(self) -> None:
        # The eval set is at fault, not the feature: no score is given. T-04
        # refuses such an eval set before a run; this is the last line.
        for name, key in (
            ("outcome_is", "outcome"),
            ("cites_required", "sources_required"),
            ("cites_only_allowed", "sources_allowed"),
            ("contains", "contains"),
            ("not_contains", "not_contains"),
            ("max_length", "max_chars"),
            ("source_in_top_k", "k"),
            ("max_text_calls", "max_text_calls"),
            ("max_call_tokens", "max_output_tokens"),
            ("citations_match", "source_patterns"),
        ):
            with self.subTest(check=name):
                expected = dict(MEETS_AND_FAILS[name][0])
                del expected[key]
                with self.assertRaises(MissingExpected):
                    FIXED_CHECKS[name](expected, MEETS_AND_FAILS[name][1])


if __name__ == "__main__":
    unittest.main()
