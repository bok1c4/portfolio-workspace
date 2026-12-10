"""How a person approves a proposal (task T-08; R-011, R-012; ADR-0002,
decision 2; docs/design.md, "A write and its approval").

Two of ADR-0002's three ways are here; the third, C-007's acceptance, is
T-10's.

- **The chat app's route,** ``by_token``: the browser sends back the
  proposal's id and the one-time token the backend gave only to it. The
  route that calls this is the HTTP layer's (T-11), not a tool.
- **An MCP elicitation,** ``by_elicitation``: the server asks the client to
  show the card and ask its user; only the user's ``accept`` with
  ``approve: true`` carries it out. The token never leaves the server here.
  A client that cannot elicit cannot write.

Neither is a tool, neither is imported by the agent, and neither takes
anything the model produced: the model never holds the token (it is not in
any message), and an elicitation's answer comes from the client's user.
Any answer but the user's accept discards the proposal. The write itself is
the executor's, with its checks on the reset marker and the record.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from . import executor
from .audit import Event
from .executor import Written
from .odoo import OdooClient
from .proposals import Proposal, Store

ELICITATION_MESSAGE = "Approve this change to the Odoo demo? Nothing is written unless you approve."
ELICITATION_SCHEMA = {
    "type": "object",
    "properties": {"approve": {"type": "boolean", "title": "Approve this change"}},
    "required": ["approve"],
}


class ApprovalRefused(Exception):
    """Nothing was written. ``code``: ``not_approved`` (unknown, used or
    expired proposal, or a wrong token), ``other_database``, ``declined``
    or ``elicitation_unsupported``."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class ElicitationUnsupported(Exception):
    """Raised by an ``elicit`` function whose client cannot elicit."""


# elicit(message, card) -> the client's answer: {"action": ..., "content": ...}
Elicit = Callable[[str, dict], Mapping[str, Any]]


def by_token(
    store: Store,
    proposal_id: str,
    token: Any,
    *,
    database: str,
    odoo: OdooClient,
    read_marker: Callable[[], str | None],
    audit: Callable[[Event], None] | None = None,
) -> Written:
    """Carry out a proposal approved in the chat app. Raises
    ``ApprovalRefused``, or ``executor.NotCarriedOut`` from the executor's
    own checks.

    The proposal is taken before the database is checked, on purpose: a
    request for the wrong database uses it up, so it fails closed and the
    visitor asks again."""
    proposal = store.take(proposal_id, token) if isinstance(token, str) else None
    if proposal is None:
        raise ApprovalRefused("not_approved")
    if proposal.database != database:
        raise ApprovalRefused("other_database")
    return _carry_out(proposal, odoo, read_marker, audit)


def _carry_out(
    proposal: Proposal,
    odoo: OdooClient,
    read_marker: Callable[[], str | None],
    audit: Callable[[Event], None] | None,
) -> Written:
    """Record the approval, write, and record the write or why it did not
    happen (R-050)."""
    fields = tuple(proposal.values)
    if audit:
        audit(Event("approval", proposal.model, proposal.record_id, fields, "approved"))
    try:
        written = executor.execute(proposal, odoo=odoo, read_marker=read_marker)
    except executor.NotCarriedOut:
        if audit:
            audit(Event("not_written", proposal.model, proposal.record_id, fields))
        raise
    if audit:
        audit(
            Event(
                "written",
                written.model,
                written.record_id,
                fields,
                written_values=written.values,
            )
        )
    return written


def by_elicitation(
    store: Store,
    proposal_id: str,
    token: str,
    *,
    elicit: Elicit,
    database: str,
    odoo: OdooClient,
    read_marker: Callable[[], str | None],
    audit: Callable[[Event], None] | None = None,
) -> Written:
    """Ask the MCP client's user, then carry out or discard the proposal.

    ``token`` is the one the store gave when the proposal was made. Between
    the proposal and the elicitation the MCP server keeps it in that MCP
    session's own state, by proposal id, never in a tool result or any
    message, since a tool result goes to the model (T-11). As in
    ``by_token``, the proposal is taken before the database is checked, so
    a wrong database uses it up and fails closed."""
    proposal = store.take(proposal_id, token)
    if proposal is None:
        raise ApprovalRefused("not_approved")
    if proposal.database != database:
        raise ApprovalRefused("other_database")
    try:
        answer = elicit(ELICITATION_MESSAGE, proposal.card())
    except ElicitationUnsupported:
        raise ApprovalRefused("elicitation_unsupported") from None
    content = answer.get("content") if isinstance(answer, Mapping) else None
    accepted = (
        isinstance(answer, Mapping)
        and answer.get("action") == "accept"
        and isinstance(content, Mapping)
        and content.get("approve") is True
    )
    if not accepted:
        if audit:
            audit(
                Event(
                    "approval",
                    proposal.model,
                    proposal.record_id,
                    tuple(proposal.values),
                    "declined",
                )
            )
        raise ApprovalRefused("declined")
    return _carry_out(proposal, odoo, read_marker, audit)
