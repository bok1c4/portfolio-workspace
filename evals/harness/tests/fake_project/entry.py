"""Entry points of the fake project. Each records what it was given."""

from __future__ import annotations

RECEIVED: list = []


def _call(kind="text"):
    return {
        "kind": kind,
        "provider": "workers-ai",
        "model": "example-model",
        "fell_back": False,
        "input_tokens": 100,
        "output_tokens": 10,
        "allowance_amount": 1.5,
        "allowance_measure": "workers_ai.unit",
    }


def answer(input):  # noqa: A002 - the contract's word
    RECEIVED.append(input)
    question = input["question"]
    if "exits" in question:
        raise SystemExit(0)
    if "crash" in question:
        raise RuntimeError("MARKER-do-not-print")
    if "refused" in question:
        raise FakeRefusal("the library refused")
    if "malformed" in question:
        return {"outcome": "answered", "text": 5, "citations": [], "calls": []}
    if "not a mapping" in question:
        return "an answer"
    if "weather" in question:
        return {"outcome": "declined", "text": "I only answer about the project.",
                "citations": [], "calls": [_call()]}
    return {
        "outcome": "answered",
        "text": "The service is written in Go.",
        "citations": [{"source": "docs/design.md", "text": "The service is written in Go."}],
        "calls": [_call(), _call("embedding")],
    }


def retrieve(input):  # noqa: A002
    RECEIVED.append(input)
    return {"sources": ["docs/design.md", "README.md"], "calls": [_call("embedding")]}


def changes_its_input(input):  # noqa: A002
    input["question"] = "changed"
    input.setdefault("earlier_turns", []).append({"role": "visitor", "text": "x"})
    return answer({"question": "anything"})


NOT_CALLABLE = 3


class FakeRefusal(Exception):
    """Stands in for platform's ModelAccessError."""


def call_using(amount, measure="workers_ai.unit", kind="text"):
    """One reported call that used `amount` of `measure`; None is unreported."""
    fell_back = measure == "openrouter.request"
    return {
        "kind": kind,
        "provider": "openrouter" if fell_back else "workers-ai",
        "model": "example-fallback" if fell_back else "example-model",
        "fell_back": fell_back,
        "input_tokens": None if amount is None else 100,
        "output_tokens": None if amount is None else 10,
        "allowance_amount": amount,
        "allowance_measure": measure,
    }


# What the next calls of `spend` report, one list of calls for each case.
SPENDING: list = []


def spend(input):  # noqa: A002
    RECEIVED.append(input)
    return {"outcome": "answered", "text": "An answer.", "citations": [],
            "calls": SPENDING.pop(0)}


PREPARED: list = []
# What `prepare` does: a callable taking nothing.
PREPARE = None


def prepare(*args, **kwargs):
    PREPARED.append((args, kwargs))
    return PREPARE()


def prepare_that_exits():
    raise SystemExit(0)


def spend_then_raise(input):  # noqa: A002
    RECEIVED.append(input)
    raise RuntimeError("after its model calls")


def spend_then_malformed(input):  # noqa: A002
    """A wrong output whose list of calls is itself well formed."""
    RECEIVED.append(input)
    return {"outcome": "answered", "text": 5, "citations": [], "calls": SPENDING.pop(0)}


def malformed_calls(input):  # noqa: A002
    RECEIVED.append(input)
    return {"outcome": "answered", "text": "x", "citations": [],
            "calls": [call_using(40), {"kind": "text"}]}


# How long the next call of `stuck` stays inside its call, in seconds.
STUCK = [0.0]


def stuck(input):  # noqa: A002
    """Stays inside the call, as a feature stuck in a model call would."""
    import time

    RECEIVED.append(input)
    time.sleep(STUCK[0])
    return {"outcome": "answered", "text": "An answer.", "citations": [], "calls": [_call()]}


# The file `spend_and_look` reads before it answers, and what it found.
LOOK_AT: list = [None]
SEEN: list = []


def spend_and_look(input):  # noqa: A002
    """Like `spend`, but first reads a file the harness keeps while it runs."""
    RECEIVED.append(input)
    SEEN.append(LOOK_AT[0].read_text() if LOOK_AT[0].exists() else None)
    calls = SPENDING.pop(0)
    if calls == "raise":
        raise RuntimeError("after its model calls")
    return {"outcome": "answered", "text": "An answer.", "citations": [], "calls": calls}


# What the project's code saw of EVALS_DRY_RUN, in its preparation and in
# its entry point (S-22; C005-16).
DRY_RUN_SEEN: list = []


def prepare_and_look():
    import os  # noqa: PLC0415 - a project's code may read the variable

    DRY_RUN_SEEN.append(("prepare", os.environ.get("EVALS_DRY_RUN")))
    return {"calls": []}


def answer_and_look(input):  # noqa: A002
    import os  # noqa: PLC0415

    DRY_RUN_SEEN.append(("entry point", os.environ.get("EVALS_DRY_RUN")))
    return answer(input)
