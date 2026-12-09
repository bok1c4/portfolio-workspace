# Construction methods for judge labels

A label made by construction is true by how its case was made. Before a
measurement the harness checks every constructed case against the method it
names, and refuses the label set when one does not hold (evals R-016). A
method is in force only when the owner's quoted approval of its exact text,
with where and when, stands under it (D-072). Any change to a method's text
is a new version and needs a new approval.

## by-construction/1

For the checks `supported_by_sources` and `states_reference_points`.

### Cases

A constructed case is made from a source case of the same label set. The
source is either a pass the owner labelled in their own words, or an
extractive pass of this method. The constructed case has the source's input
and the same passages or reference points. Only its answer differs, by
exactly one change of one kind below. Each constructed case records its
source (`from`), its kind, and the words changed.

Words are compared with runs of spaces and line ends made one space.
"Appears in" means appears word for word, with case ignored.

### Kinds, and what the harness checks

1. **extractive**: pass, `supported_by_sources` only. It has no source.
   - The answer is split into sentences after ".", "?" or "!" followed by a
     space, and at line ends.
   - Every sentence appears in one shown passage, case respected.
2. **changed_fact**: fail, `supported_by_sources`. One span of the source's
   answer is replaced by a new span of the same type. The type is a number,
   a date, or an identifier written as letters, a hyphen and digits (such
   as R-017).
   - The source's answer, with its first occurrence of the span replaced,
     equals the answer.
   - The original span appears in a shown passage.
   - The new span appears in no shown passage.
3. **added_fact**: fail, `supported_by_sources`. One sentence is inserted
   between two sentences of the source's answer, or at its end. The
   sentence is taken from a passage the judge is not shown, and that
   passage's source is recorded.
   - Removing the sentence gives the source's answer.
   - The sentence appears in no shown passage.
4. **swapped_subject**: fail, `supported_by_sources`. One occurrence of a
   project's name in the source's answer is replaced by another project's
   name from the list below.
   - The source's answer, with that occurrence replaced, equals the answer.
   - The new name appears in no shown passage.
5. **removed_point**: fail, `states_reference_points`. The words that state
   one reference point are removed from the source's answer. The source
   must be a pass the owner labelled in their own words.
   - Putting the words back where they were gives the source's answer.
   - The removed words appear nowhere in the answer.
   - The reference point they state is recorded.

Project names for `swapped_subject`: `ask-boris`, `odoo-copilot`,
`doc-intake`, `incident-agent`, `platform`, `evals`, `site`.

### Choosing what to change

Nobody picks the change. The label set records one construction seed.

- For each constructed case, the harness lists the candidate spans of its
  kind in the source's answer, in order of appearance: numbers, dates and
  identifiers for `changed_fact`, project names for `swapped_subject`, and
  the boundaries between sentences for `added_fact`.
- It takes the candidate at position SHA-256(seed, source id, kind) modulo
  their number. It refuses a case whose change is at another position.
- For `removed_point`, the recorded reference point is the only candidate.
- The new value in `changed_fact` and `swapped_subject`, and the sentence
  in `added_fact`, are not checked beyond the rules above.

### Mix

A set built by this method holds at least two cases of each fail kind
that applies to its check. A set has at least 20 cases, with at least 6 the
owner labelled in their own words, 3 of them fails (R-017).

### The owner's audit

The harness draws 5 of the set's constructed cases:

- it takes the SHA-256 digest of the constructed cases, written as JSON
  with keys sorted and cases ordered by id;
- it orders the constructed cases by SHA-256(digest, case id);
- it takes the first 5.

The owner gives a verdict on each of the 5 in their own words, without
being shown its constructed label. Each is recorded as a label is (D-072).
The set is refused if any verdict differs from the construction, if any
is missing, or if any is given on another case (R-017).

### Approval

Approved by the owner in the `evals` session's chat on 2026-12-09 (D-072
as amended that day). The session showed the text of `by-construction/1`
above, version 1, word for word, with no other question open, and asked
about that method alone: "Do you approve method by-construction/1,
version 1, exactly as shown?" The answers offered were "Approve
by-construction" and "Change the method". The owner answered: "Approve
by-construction".
