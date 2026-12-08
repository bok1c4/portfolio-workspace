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
| `contracts/examples/c-001/invalid-build-paths-absolute.yaml` | yes | Written by hand as a deliberately invalid example of C-001; every name and value is invented |
| `contracts/examples/c-001/invalid-empty.yaml` | yes | Written by hand as a deliberately invalid example of C-001; every name and value is invented |
| `contracts/examples/c-001/invalid-missing-tests.yaml` | yes | Written by hand as a deliberately invalid example of C-001; every name and value is invented |
| `contracts/examples/c-001/invalid-railway-always-on.yaml` | yes | Written by hand as a deliberately invalid example of C-001; every name and value is invented |
| `contracts/examples/c-001/invalid-railway-database.yaml` | yes | Written by hand as a deliberately invalid example of C-001; every name and value is invented |
| `contracts/examples/c-001/invalid-railway-no-memory-budget.yaml` | yes | Written by hand as a deliberately invalid example of C-001; every name and value is invented |
| `contracts/examples/c-001/invalid-railway-volume.yaml` | yes | Written by hand as a deliberately invalid example of C-001; every name and value is invented |
| `contracts/examples/c-001/invalid-none-memory-budget.yaml` | yes | Written by hand as a deliberately invalid example of C-001; every name and value is invented |
| `contracts/examples/c-001/invalid-unsupported-target.yaml` | yes | Written by hand as a deliberately invalid example of C-001; every name and value is invented |
| `contracts/examples/c-001/invalid-vercel-build-paths.yaml` | yes | Written by hand as a deliberately invalid example of C-001; every name and value is invented |
| `contracts/examples/c-001/invalid-vercel-release.yaml` | yes | Written by hand as a deliberately invalid example of C-001; every name and value is invented |
| `contracts/examples/c-001/invalid-watch-paths.yaml` | yes | Written by hand as a deliberately invalid example of C-001; every name and value is invented |
| `contracts/examples/c-001/valid-no-evals.yaml` | yes | Written by hand as a valid example of C-001; every name and value is invented |
| `contracts/examples/c-001/valid-none.yaml` | yes | Written by hand as a valid example of C-001; every name and value is invented |
| `contracts/examples/c-001/valid-railway.yaml` | yes | Written by hand as a valid example of C-001; every name and value is invented |
| `contracts/examples/c-001/valid-vercel.yaml` | yes | Written by hand as a valid example of C-001; every name and value is invented |
