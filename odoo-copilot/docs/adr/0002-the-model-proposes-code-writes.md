# ADR-0002: The model proposes, code writes

- Status: Accepted 2026-12-09, with the design's approval
- Date: 2026-12-09
- Related: R-010 to R-014, R-017, R-071, R-086, C-007

## Context

Nothing may be written without a person's approval (R-011), and the model
must not be able to give that approval (R-012). The model sees records and
files that visitors wrote, so text in them may try to steer it (R-017).

## Decision

1. **Write tools store, they never write.** Every tool the model can call
   that changes data only stores a proposal: its exact payload,
   before-values, a hash and its reset period. The proposal is held in the
   backend's memory, never in a database (D-049, R-111). The model never
   holds a tool that writes.
2. **Approval comes from outside the model,** in one of three ways:
   - the chat app's approval route, with a one-time token the backend gives
     only to the browser;
   - an MCP elicitation that the client shows to its user;
   - C-007's acceptance, which `doc-intake`'s reviewer gives.

   None of the three is a tool, and none takes input the model produced.
3. **The executor replays the stored payload exactly.** If the proposal
   changed, it is a new proposal with a new approval. Just before the write,
   in the approval's own request, it reads the reset marker. If the marker
   changed or reads `resetting`, it refuses (ADR-0005).
4. **No model call happens on approval** (R-071).

## Alternatives considered

- **A write tool with a "confirmed" argument.** The model could set it, so
  this fails R-012.
- **The client's own tool-confirmation dialogs.** They differ by client.
  Some can be turned off by the user once for all calls, and our chat app is
  not an MCP client.
- **A second model call to judge each write.** It costs units, and it is
  still a model deciding.

## Consequences

- R-011 is proven by tests with a chaos model, for every tool, for free.
- **MCP clients without elicitation cannot write.** They can still read.
  The setup guide says so.
- Proposals live for 30 minutes, in memory, in the one replica. An approval
  after that, after a restart, or after a reset asks the visitor to ask
  again.
