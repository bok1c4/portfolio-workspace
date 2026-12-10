"""One read of a document (design task T-04; `reader`; ADR-0001).

Run against platform's fakes of the gateway and the count store (C-009,
"Conformance"), so no model is called and no key is used. The fake image
model answers with the text a test scripts.

R-001: an id outside the fixed set is refused and no model is called.
R-010: a read that succeeds returns every header field and every line, in
the document's order. R-011: the extraction names its document.
R-015: a model output that is not in the expected form ends `read_failed`,
and nothing is offered for review.
R-016: every read ends in exactly one of `read`, `limit_reached`,
`no_capacity` and `read_failed`.
R-017: one read is one question; a seventh counted call is never made.
R-018: only a read calls a model.
R-055: a read ends within 120 seconds.
R-065: no model is named in production.
"""

import ast
import json
from pathlib import Path

import pytest
from portfolio_platform import models
from portfolio_platform_fakes.gateway import Step
from portfolio_platform_fakes.model_access import ModelAccessFakes

from doc_intake import documents, reader

PACKAGE = Path(__file__).resolve().parent.parent / "doc_intake"
ADDRESS = "203.0.113.7"
BIG_SHARE = {"share.workers-ai": 100_000}


def _value(text, state="read"):
    return {"text": text, "state": state}


def _answer(**changes) -> dict:
    """What a model that read inv-001 rightly would write."""
    fields = {
        "vendor_name": _value("Kroonmeer Kantoorgoed B.V."),
        "vendor_vat": _value("NL123456782B01"),
        "bill_reference": _value("KK-2026-1103"),
        "bill_date": _value("2026-11-03"),
        "due_date": _value("2026-12-03"),
        "currency": _value("EUR"),
        "untaxed": _value("173.10"),
        "tax": _value("36.36"),
        "total": _value("209.46"),
    }
    fields.update(changes)
    lines = [
        {
            "description": _value("A4 copy paper, box of 5 reams"),
            "quantity": _value("4"),
            "unit_price": _value("23.90"),
            "tax_rate": _value("21"),
        },
        {
            "description": _value("Ballpoint pens, blue, pack of 50"),
            "quantity": _value("2"),
            "unit_price": _value("11.45"),
            "tax_rate": _value("21"),
        },
    ]
    return {"fields": fields, "lines": lines}


def _script(fakes, *texts):
    """The fake image model answers the read's calls with these texts, in
    order; past the last, it answers with the last."""
    left = list(texts)

    def before(recorded):
        if recorded.path.endswith("/chat/completions"):
            text = left.pop(0) if len(left) > 1 else left[0]
            fakes.gateway.workers_ai = Step(text=text, tokens_in=300, tokens_out=450)

    fakes.gateway.on_request = before


def _read(fakes=None, document="inv-001", **options):
    return reader.read(document, ADDRESS, **options)


# R-001


def test_r001_an_unknown_document_is_refused_before_any_model_call():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        with pytest.raises(documents.UnknownDocument):
            reader.read("inv-999", ADDRESS)
        assert fakes.gateway.chat_requests() == []
        assert fakes.store.store.dump()["questions"] == []


# R-010, R-011


def test_r010_r011_a_read_returns_every_field_and_line_and_names_its_document():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        _script(fakes, json.dumps(_answer()))
        result = _read()
    assert result.outcome == "read"
    extraction = result.extraction
    assert extraction.document == "inv-001"
    assert list(extraction.fields) == list(reader.HEADER_FIELDS)
    assert extraction.fields["bill_reference"].text == "KK-2026-1103"
    assert [line["description"].text for line in extraction.lines] == [
        "A4 copy paper, box of 5 reams",
        "Ballpoint pens, blue, pack of 50",
    ]
    assert all(list(line) == list(reader.LINE_FIELDS) for line in extraction.lines)


def test_r010_the_states_the_model_gives_are_kept_for_the_flags():
    answer = _answer(
        bill_date=_value(None, "unreadable"),
        due_date=_value(None, "missing"),
    )
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        _script(fakes, json.dumps(answer))
        result = _read()
    fields = result.extraction.fields
    assert (fields["bill_date"].text, fields["bill_date"].state) == (None, "unreadable")
    assert (fields["due_date"].text, fields["due_date"].state) == (None, "missing")


def test_r010_a_value_given_with_a_state_other_than_read_is_dropped():
    # Only a value the model says it read is kept; the rest are no value.
    answer = _answer(bill_date=_value("2026-11-03", "unreadable"))
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        _script(fakes, json.dumps(answer))
        field = _read().extraction.fields["bill_date"]
    assert (field.text, field.state) == (None, "unreadable")


def test_r010_an_answer_in_a_fenced_block_is_read():
    # platform OQ-094: JSON asked for in the prompt came back fenced.
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        _script(fakes, "```json\n" + json.dumps(_answer()) + "\n```")
        assert _read().outcome == "read"


# R-015


@pytest.mark.parametrize(
    "text",
    [
        "I could not read this invoice.",
        json.dumps({"fields": {}, "lines": []}),
        json.dumps({**_answer(), "fields": {**_answer()["fields"], "total": "209.46"}}),
        json.dumps(_answer(total=_value("209.46", "guessed"))),
        json.dumps(_answer(total=_value("", "read"))),
        json.dumps({"fields": _answer()["fields"], "lines": [{"description": _value("x")}]}),
    ],
    ids=["prose", "empty", "bare-value", "unknown-state", "empty-read", "short-line"],
)
def test_r015_an_answer_not_in_the_expected_form_ends_read_failed(text):
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        _script(fakes, text)
        result = _read()
        assert len(fakes.gateway.chat_requests()) == 2  # asked once more
    assert result.outcome == "read_failed"
    assert result.extraction is None


def test_r015_a_malformed_answer_is_asked_for_once_more():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        _script(fakes, "not JSON", json.dumps(_answer()))
        result = _read()
        assert len(fakes.gateway.chat_requests()) == 2
    assert result.outcome == "read"
    assert len(result.calls) == 2


def test_r015_an_answer_with_no_lines_is_read_failed():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        _script(fakes, json.dumps({**_answer(), "lines": []}))
        assert _read().outcome == "read_failed"


# R-016


def test_r016_a_visitor_at_the_daily_limit_is_limit_reached():
    limits = {**BIG_SHARE, "visitor.limit": 1}
    with ModelAccessFakes("production", limits=limits) as fakes:
        _script(fakes, json.dumps(_answer()))
        assert _read().outcome == "read"
        result = _read()
        assert len(fakes.gateway.chat_requests()) == 1
    assert (result.outcome, result.limit) == ("limit_reached", "per_visitor")
    assert result.extraction is None


def test_r016_a_spent_daily_share_is_limit_reached():
    with ModelAccessFakes("production", limits={"share.workers-ai": 0}) as fakes:
        result = _read()
        assert fakes.gateway.chat_requests() == []
    assert (result.outcome, result.limit) == ("limit_reached", "daily")


def test_r016_the_image_model_refusing_for_capacity_is_no_capacity():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        fakes.gateway.workers_ai = Step(kind="quota")
        result = _read()
    assert result.outcome == "no_capacity"
    assert result.extraction is None


def test_r016_any_other_failure_is_read_failed():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        fakes.gateway.workers_ai = Step(kind="error", status=500)
        result = _read()
    assert result.outcome == "read_failed"


def test_r016_every_outcome_is_one_of_four():
    assert reader.OUTCOMES == ("read", "limit_reached", "no_capacity", "read_failed")


def test_r016_refusals_can_be_passed_on_for_an_eval_run():
    # C-005, C005-14: an eval entry point lets the library's refusals reach
    # the harness instead of turning them into an outcome.
    with ModelAccessFakes("development", limits={"share.workers-ai": 0}):
        with pytest.raises(models.LimitReached):
            reader.read("inv-001", models.NOT_A_VISITOR, pass_refusals=True)


# R-017, R-018


def test_r017_one_read_is_one_question_even_when_asked_twice():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        _script(fakes, "not JSON", json.dumps(_answer()))
        _read()
        assert len(fakes.store.store.dump()["questions"]) == 1
        _read()
        assert len(fakes.store.store.dump()["questions"]) == 2


def test_r017_a_question_at_its_limit_ends_read_failed():
    class Full:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def generate(self, *args, **kwargs):
            raise models.LimitReached("full", limit="per_question")

    result = reader.read("inv-001", ADDRESS, open_question=lambda address: Full())
    assert result.outcome == "read_failed"


def test_r017_a_read_makes_at_most_two_counted_calls():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        _script(fakes, "not JSON")
        _read()
        assert len(fakes.gateway.chat_requests()) == 2 <= 6


def test_r018_only_the_reader_imports_the_model_library():
    importers = []
    for path in sorted(PACKAGE.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
            if any(n == "portfolio_platform.models" for n in names):
                importers.append(path.name)
    assert sorted(set(importers)) == ["reader.py"]


# R-055


def test_r055_no_second_call_once_too_little_of_the_two_minutes_is_left():
    times = iter([0.0, 56.0, 56.0])
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        _script(fakes, "not JSON", json.dumps(_answer()))
        result = _read(clock=lambda: next(times))
        assert len(fakes.gateway.chat_requests()) == 1
    assert result.outcome == "read_failed"


def test_r055_a_read_that_ends_past_two_minutes_is_read_failed():
    times = iter([0.0, 121.0])
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        _script(fakes, json.dumps(_answer()))
        result = _read(clock=lambda: next(times))
    assert result.outcome == "read_failed"


# R-065 and how the request is made (ADR-0001)


def test_r065_a_production_read_names_no_model_and_sends_the_page_as_a_data_address():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        _script(fakes, json.dumps(_answer()))
        result = _read(document="inv-004")
        (request,) = fakes.gateway.chat_requests()
    body = request.body
    assert body["model"] == models.ROUTE_MODEL
    parts = [p for m in body["messages"] if isinstance(m["content"], list) for p in m["content"]]
    images = [p["image_url"]["url"] for p in parts if p["type"] == "image_url"]
    assert [i[:23] for i in images] == ["data:image/jpeg;base64,"]
    assert body["response_format"]["type"] == "json_schema"
    assert body["max_tokens"] == reader.MAX_OUTPUT_TOKENS
    assert [c["kind"] for c in result.calls] == ["text"]
    assert result.calls[0]["input_tokens"] == 300
