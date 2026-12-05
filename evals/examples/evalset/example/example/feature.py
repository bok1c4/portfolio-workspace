"""The entry points of the guide's example (contract C-005, C005-5, C005-6).

A tiny question answerer over two made-up passages. It shows the three
things an entry point owes the harness:

- it takes the case's `input` and nothing else;
- it returns the output of its kind, with every model call it made;
- it lets the client library's refusals pass (C005-14): no `try` around a
  model call turns a `ModelAccessError` into an answer.
"""

from __future__ import annotations

from portfolio_platform import models

PASSAGES = {
    "docs/design.md#language": "The example service is written in Go.",
    "docs/design.md#storage": "The example service keeps its data in PostgreSQL.",
}
WORDS = {
    "docs/design.md#language": ("language", "written"),
    "docs/design.md#storage": ("data", "keep", "store"),
}


def _call(kind, answer):
    """One model call, as C005-6 wants it reported."""
    return {
        "kind": kind,
        "provider": answer.provider,
        "model": answer.model,
        "fell_back": getattr(answer, "fell_back", False),
        "input_tokens": answer.usage.input_tokens,
        "output_tokens": answer.usage.output_tokens,
        "allowance_amount": answer.usage.allowance_amount,
        "allowance_measure": answer.usage.allowance_measure,
    }


def _find(question):
    """The sources whose words the question uses, best first."""
    text = question.lower()
    hits = [(sum(word in text for word in words), source) for source, words in WORDS.items()]
    return [source for count, source in sorted(hits, reverse=True) if count]


def prepare():
    """Run once before the cases: here, embed the passages."""
    embedded = models.embed(list(PASSAGES.values()))
    return {"calls": [_call("embedding", embedded)]}


def retrieve(input):  # noqa: A002 - the contract's word
    embedded = models.embed([input["question"]])
    return {"sources": _find(input["question"]), "calls": [_call("embedding", embedded)]}


def answer(input):  # noqa: A002 - the contract's word
    question = input["question"]
    # An earlier turn may carry the subject of a follow-up question.
    asked = " ".join([t["text"] for t in input.get("earlier_turns", [])] + [question])
    embedded = models.embed([question])
    calls = [_call("embedding", embedded)]
    sources = _find(question) or _find(asked)
    if not sources:
        return {
            "outcome": "declined",
            "text": "I can only answer questions about the example service.",
            "citations": [],
            "calls": calls,
        }
    passages = "\n".join(PASSAGES[source] for source in sources)
    written = models.generate(
        [
            {"role": "system", "content": f"Answer from these passages only:\n{passages}"},
            {"role": "user", "content": question},
        ]
    )
    calls.append(_call("text", written))
    return {
        "outcome": "answered",
        "text": written.text or "",
        "citations": [{"source": source, "text": PASSAGES[source]} for source in sources],
        "calls": calls,
    }
