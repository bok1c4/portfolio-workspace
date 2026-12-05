"""The seven results and their wording (design task T-02).

Contract C-006, rules C006-8 and C006-9, and SPEC.md R-010, R-013, R-014
and R-040. Tests named `test_c006_...` prove a rule of the contract that
no single requirement states on its own.
"""

from datetime import UTC, datetime

import pytest

from ask_boris import results
from ask_boris.results import Citation

NOW = datetime(2026, 12, 5, 14, 30, tzinfo=UTC)

CITATION = Citation(
    number=1,
    title="Spec: ask-boris",
    section="R-005: Says when it does not know",
    kind="repository",
    url="https://github.com/bok1c4/portfolio-workspace/blob/0000000/ask-boris/SPEC.md",
)


def _all_seven():
    return {
        "answered": results.answered("It returns does not know [1].", [CITATION]),
        "does_not_know": results.does_not_know(),
        "declined": results.declined("out_of_scope", suggestion="What is ask-boris?"),
        "limit_reached": results.limit_reached("per_visitor", now=NOW),
        "no_capacity": results.no_capacity(),
        "unavailable": results.unavailable(),
        "invalid_request": results.invalid_request("The question is longer than 500 characters."),
    }


# --- C006-8: the closed set, its statuses and which fields are set ---------


def test_c006_8_there_are_exactly_seven_kinds_of_result():
    assert set(results.KINDS) == set(_all_seven())
    assert len(results.KINDS) == 7


@pytest.mark.parametrize(
    ("kind", "status"),
    [
        ("answered", 200),
        ("does_not_know", 200),
        ("declined", 200),
        ("limit_reached", 429),
        ("no_capacity", 503),
        ("unavailable", 503),
        ("invalid_request", 400),
    ],
)
def test_c006_8_each_kind_has_its_http_status(kind, status):
    assert _all_seven()[kind].http_status == status


def test_c006_8_only_an_answered_result_carries_citations():
    for kind, result in _all_seven().items():
        if kind == "answered":
            assert result.citations == (CITATION,)
        else:
            assert result.citations == ()


def test_c006_8_an_answered_result_without_a_citation_cannot_be_built():
    with pytest.raises(ValueError):
        results.answered("An answer with nothing behind it.", [])


def test_c006_8_does_not_know_points_to_the_contact_page():
    result = results.does_not_know()
    assert result.point_to_contact is True
    assert "contact" in result.text.lower()


def test_c006_8_declined_carries_a_suggestion_and_no_other_result_does():
    for kind, result in _all_seven().items():
        if kind == "declined":
            assert result.suggestion == "What is ask-boris?"
        else:
            assert result.suggestion is None


@pytest.mark.parametrize(
    "fields",
    [
        {"kind": "answer", "text": "x"},  # not one of the seven
        {"kind": "answered", "text": "x"},  # an answer with no citation
        {"kind": "does_not_know", "text": "x", "citations": (CITATION,)},
        {"kind": "unavailable", "text": "x", "suggestion": "Ask this instead."},
        {"kind": "declined", "text": "x"},  # a decline with no suggestion
        {"kind": "limit_reached", "text": "x"},  # no limit named
        {"kind": "limit_reached", "text": "x", "limit": "hourly"},
        {"kind": "no_capacity", "text": "x", "limit": "daily"},
        {"kind": "limit_reached", "text": "x", "limit": "per_question", "resets_at": "x"},
        {"kind": "limit_reached", "text": "x", "limit": "daily"},  # no time given
        {"kind": "unavailable", "text": "x", "resets_at": "2026-12-06T00:00:00Z"},
        {"kind": "unavailable", "text": ""},
    ],
)
def test_c006_8_a_result_that_breaks_the_contract_cannot_be_built_directly(fields):
    # The helper functions are the intended way to build a result, but
    # nothing stops other code from building one directly, so the fields
    # are checked there too.
    with pytest.raises(ValueError):
        results.Result(**fields)


# --- C006-9: the fields of a result ---------------------------------------


def test_c006_9_every_result_has_every_field_as_json():
    fields = {
        "result",
        "text",
        "citations",
        "suggestion",
        "point_to_contact",
        "limit",
        "resets_at",
    }
    for kind, result in _all_seven().items():
        body = result.to_json()
        assert set(body) == fields
        assert body["result"] == kind
        assert isinstance(body["text"], str) and body["text"].strip()
        assert isinstance(body["citations"], list)
        assert isinstance(body["point_to_contact"], bool)


def test_c006_9_a_citation_has_the_five_fields_of_the_contract():
    body = results.answered("It returns does not know [1].", [CITATION]).to_json()
    assert body["citations"] == [
        {
            "number": 1,
            "title": "Spec: ask-boris",
            "section": "R-005: Says when it does not know",
            "kind": "repository",
            "url": "https://github.com/bok1c4/portfolio-workspace/blob/0000000/ask-boris/SPEC.md",
        }
    ]


def test_c006_9_a_citation_of_an_unknown_kind_or_without_https_cannot_be_built():
    with pytest.raises(ValueError):
        Citation(number=1, title="t", section=None, kind="blog", url="https://example.org/")
    with pytest.raises(ValueError):
        Citation(number=1, title="t", section=None, kind="site", url="http://example.org/")
    with pytest.raises(ValueError):
        Citation(number=0, title="t", section=None, kind="site", url="https://example.org/")


# --- R-013: a limit is told apart ------------------------------------------


def test_r013_the_visitors_daily_limit_names_itself_and_when_it_starts_again():
    result = results.limit_reached("per_visitor", now=NOW)
    assert result.kind == "limit_reached"
    assert result.limit == "per_visitor"
    assert result.resets_at == "2026-12-06T00:00:00Z"
    assert "00:00 UTC" in result.text


def test_r013_the_days_share_names_itself_and_when_it_starts_again():
    result = results.limit_reached("daily", now=NOW)
    assert result.limit == "daily"
    assert result.resets_at == "2026-12-06T00:00:00Z"
    assert "00:00 UTC" in result.text


def test_r013_a_questions_own_limit_says_another_question_can_be_asked():
    result = results.limit_reached("per_question", now=NOW)
    assert result.limit == "per_question"
    assert result.resets_at is None
    assert "another question" in result.text.lower()
    assert "00:00" not in result.text


def test_r013_the_three_limits_have_three_different_wordings():
    texts = {
        results.limit_reached(limit, now=NOW).text
        for limit in ("per_visitor", "per_question", "daily")
    }
    assert len(texts) == 3


def test_r013_resets_at_is_the_next_midnight_utc_whatever_the_callers_time_zone():
    from datetime import timedelta, timezone

    # 2026-12-05 23:30 in a zone two hours ahead is 21:30 UTC the same day.
    ahead = datetime(2026, 12, 5, 23, 30, tzinfo=timezone(timedelta(hours=2)))
    assert results.limit_reached("daily", now=ahead).resets_at == "2026-12-06T00:00:00Z"
    # One second before midnight UTC still gives the midnight that follows.
    late = datetime(2026, 12, 5, 23, 59, 59, tzinfo=UTC)
    assert results.limit_reached("daily", now=late).resets_at == "2026-12-06T00:00:00Z"
    # Exactly midnight gives the next one, not the moment itself.
    midnight = datetime(2026, 12, 6, 0, 0, tzinfo=UTC)
    assert results.limit_reached("daily", now=midnight).resets_at == "2026-12-07T00:00:00Z"


def test_r013_a_time_without_a_zone_is_refused():
    with pytest.raises(ValueError):
        results.limit_reached("daily", now=datetime(2026, 12, 5, 14, 30))


def test_r013_an_unknown_limit_is_refused():
    with pytest.raises(ValueError):
        results.limit_reached("hourly", now=NOW)


def test_r013_a_limit_result_holds_no_citation_and_no_answer():
    for limit in ("per_visitor", "per_question", "daily"):
        result = results.limit_reached(limit, now=NOW)
        assert result.citations == ()
        assert "[" not in result.text


# --- R-014: no capacity is told apart --------------------------------------


def test_r014_no_capacity_is_its_own_result_and_promises_no_time():
    result = results.no_capacity()
    assert result.kind == "no_capacity"
    assert result.resets_at is None
    assert result.limit is None
    for promise in ("00:00", "UTC", "minute", "hour", "tomorrow", "second"):
        assert promise not in result.text


# --- R-040: failures are told apart ----------------------------------------


def test_r040_unavailable_is_its_own_result_with_one_fixed_wording():
    result = results.unavailable()
    assert result.kind == "unavailable"
    assert result.text != results.no_capacity().text
    # It takes no argument at all, so no detail of a failure, no key and no
    # address can ever be put into it.
    with pytest.raises(TypeError):
        results.unavailable("connection to db.example.org refused")  # type: ignore[call-arg]


def test_r040_no_capacity_takes_no_detail_either():
    with pytest.raises(TypeError):
        results.no_capacity("quota exceeded for key abc")  # type: ignore[call-arg]


# --- R-010: English only ---------------------------------------------------


def test_r010_a_question_in_another_language_is_declined_in_english():
    result = results.declined("not_english", suggestion="What is ask-boris?")
    assert result.kind == "declined"
    assert "english" in result.text.lower()
    assert result.text != results.declined("out_of_scope", suggestion="x").text


def test_r010_every_wording_of_this_module_is_plain_english_text():
    for result in _all_seven().values():
        assert result.text.isascii()
        # One line of plain text: the page shows it as text (C006-9).
        assert "\n" not in result.text
        assert "<" not in result.text and ">" not in result.text


def test_r010_an_unknown_reason_to_decline_is_refused():
    with pytest.raises(ValueError):
        results.declined("too_hard", suggestion="x")
