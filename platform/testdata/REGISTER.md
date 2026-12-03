# Data register

This register lists every data file and fixture under the watched folders of
`platform/` (`testdata/` and `contracts/examples/`). The check in
`internal/dataregister` fails when a file on disk is not listed here, or when a
listed file does not exist.

Every entry states whether the file is synthetic and how it was made. No client
or employer data, code or schemas may appear in this platform (root CLAUDE.md,
rule 6). Demo data is synthetic.

| Path | Synthetic | How it was made |
| --- | --- | --- |
