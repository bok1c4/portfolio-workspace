# ADR-0005: Diagrams are drawn in the browser

- Status: Accepted
- Date: 2026-12-06
- Related: R-012, R-019, R-026, R-064

## Context

The workspace's diagrams are Mermaid text inside Markdown
(../../../shared/CONVENTIONS.md). A visitor should see the drawing (R-012),
a reader without scripts should still get the text (R-019), and a diagram
that cannot be drawn must not break the build (R-012).

## Decision

A Mermaid block is put on the page as its text. A script, loaded only on
pages that hold such a block and only after the text is shown, draws the
diagram in place of the text, in its strictest mode. When drawing fails the
text stays.

## Alternatives considered

- **Draw at build time into pictures.** Smaller pages and no script, but it
  needs a headless browser in every build, and one diagram with a syntax
  error in any project would have to be caught and replaced by text
  anyway.
- **Show the text only, with a link to GitHub**, which draws Mermaid
  itself. Fails R-012.

## Consequences

- R-019 holds without extra work: the page's content is the text.
- A broken diagram in another project costs nothing but the drawing.
- Pages with a diagram load a large script. It is fetched from the site
  itself, not from a third party (R-067), and a document page is among the
  pages whose score is measured.
- The drawing is not in the page for programs that do not run scripts,
  such as the reader of `ask-boris`; they get the text, which is what they
  can use.
