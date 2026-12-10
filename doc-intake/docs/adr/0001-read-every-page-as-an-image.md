# ADR-0001: Read every page as an image, in one call

- Status: Accepted 2026-12-10, with the design's approval
- Date: 2026-12-10
- Related: OQ-019, OQ-011, OQ-025, R-010, R-017, R-050, R-077, C-009, D-050

## Context

The fixed set holds PDFs with a text layer and scans (R-003). A model can
be given the page as an image, or the PDF's text, or both. Platform's
library sends a request with an image only to the one model that reads
images, with no fallback (C009-6, D-052). `platform` checked on 2026-12-09
that a full A4 invoice page at 150 dpi, clean and degraded, is read that
way in about 11 seconds for 16 to 17 units, and that every field it printed
was right (OQ-011). A text call to the medium model costs about 4 units.

## Decision

Every document, PDF or scan, is read by rendering its pages to images and
sending them in one call to the image model, with the fields asked for as
JSON. The PDF's text layer is not used in the first version.

## Alternatives considered

- **Text layer for PDFs, image for scans.** Cheaper for PDFs and exact in
  what it reads. But it is two readers with two prompts and two failure
  modes, and the eval set's 3 PDF cases would measure a different path
  from its 6 scan cases. It is the first thing to try if PDFs read worse
  than scans, measured by the same cases.
- **Both, and compare.** Two calls for every PDF, and code to decide when
  they disagree. More to build and to explain before anything is measured.
- **Text from an OCR library, then a text model.** A second reading step
  with its own errors, and a library to keep in memory on Railway.

## Consequences

- One reader, one prompt, one measurement over every form.
- A read costs about 17 units a page, against about 4 for a text call. At
  production's share that is fewer reads a day; it is still a small part
  of the share.
- When the image model has no allowance left, nothing can be read at all:
  there is no fallback for images.
- What is tried after this gets its own ADR with its figures (R-077).
