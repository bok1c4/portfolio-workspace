package main

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const keySchemaFile = "../../keys/record.schema.json"
const committedRecord = "../../keys/record.yaml"

func writeFile(t *testing.T, path, body string) string {
	t.Helper()
	if err := os.WriteFile(path, []byte(body), 0o644); err != nil {
		t.Fatal(err)
	}
	return path
}

const goodRecord = `schema_version: 1
production_only_providers: [railway]
keys:
  - name: RAILWAY_API_TOKEN
    identifier: id-1
    provider: railway
    environment: production
    created: 2026-12-01
    used_in_dev_or_test: false
  - name: SVC_KEY
    identifier: id-2
    provider: railway
    environment: production
    created: 2026-12-01
    used_in_dev_or_test: false
`

// TestR039KeysCheckPassesOnCommittedRecord proves R-039 and R-041 for the
// committed record, with no host source: status 0 and one stderr line saying
// the host comparison was skipped.
func TestR039KeysCheckPassesOnCommittedRecord(t *testing.T) {
	root := t.TempDir()
	status, out, errs := exec(t, "keys", "check", "--root", root, "--record", committedRecord, "--record-schema", keySchemaFile)
	if status != 0 || out != "" {
		t.Fatalf("status %d, out %q, err %q", status, out, errs)
	}
	if strings.Count(errs, "\n") != 1 || !strings.Contains(errs, "host comparison skipped") {
		t.Fatalf("want one skipped line on stderr, got %q", errs)
	}
}

// TestR041KeysCheckPrintsSortedLinesAndExitsOne proves R-041: a production
// key marked used and a secret-looking note give status 1, sorted lines.
func TestR041KeysCheckPrintsSortedLinesAndExitsOne(t *testing.T) {
	root := t.TempDir()
	rec := writeFile(t, filepath.Join(root, "record.yaml"), strings.Replace(goodRecord,
		"used_in_dev_or_test: false", "used_in_dev_or_test: true", 1))
	status, out, _ := exec(t, "keys", "check", "--root", root, "--record", rec, "--record-schema", keySchemaFile)
	if status != 1 || strings.TrimSpace(out) != "RAILWAY_API_TOKEN: production key is marked used_in_dev_or_test: replace it before a production deploy (R-041)" {
		t.Fatalf("status %d, out %q", status, out)
	}
	bad := writeFile(t, filepath.Join(root, "bad.yaml"), strings.Replace(goodRecord, "id-1", "ghp_abcdefghijklmnopqrst", 1))
	status, out, _ = exec(t, "keys", "check", "--root", root, "--record", bad, "--record-schema", keySchemaFile)
	if status != 1 || !strings.HasSuffix(strings.TrimSpace(out), "(R-040)") || strings.Contains(out, "ghp_") {
		t.Fatalf("status %d, out %q", status, out)
	}
}

func hostProject(t *testing.T, root string) {
	t.Helper()
	writeDesc(t, root, "alpha", railway("alpha", "keys: [SVC_KEY, MISSING_KEY]\n"))
}

// TestR006KeysCheckNamesMissingKeyOnHost proves R-006 and R-041 against a
// host names file.
func TestR006KeysCheckNamesMissingKeyOnHost(t *testing.T) {
	root := t.TempDir()
	hostProject(t, root)
	rec := writeFile(t, filepath.Join(root, "record.yaml"), goodRecord)
	host := writeFile(t, filepath.Join(root, "host.json"), `{"alpha": ["SVC_KEY", "STRAY_KEY"]}`)
	status, out, errs := exec(t, "keys", "check", "--root", root, "--record", rec, "--record-schema", keySchemaFile,
		"--host-names", host, "--schema", schemaFile)
	want := "MISSING_KEY: required by service `alpha` but missing on the host (R-006)\n" +
		"STRAY_KEY: held by the host for service `alpha` but not in the record as a production key (R-041)\n"
	if status != 1 || out != want {
		t.Fatalf("status %d, out %q, err %q", status, out, errs)
	}
	if strings.Contains(errs, "skipped") {
		t.Errorf("host comparison ran, it must not say skipped: %q", errs)
	}
}

// TestR006KeysCheckPassesWhenHostMatches: the host holds exactly the names.
func TestR006KeysCheckPassesWhenHostMatches(t *testing.T) {
	root := t.TempDir()
	writeDesc(t, root, "alpha", railway("alpha", "keys: [SVC_KEY]\n"))
	rec := writeFile(t, filepath.Join(root, "record.yaml"), goodRecord)
	host := writeFile(t, filepath.Join(root, "host.json"), `{"alpha": ["SVC_KEY"]}`)
	status, out, errs := exec(t, "keys", "check", "--root", root, "--record", rec, "--record-schema", keySchemaFile,
		"--host-names", host, "--schema", schemaFile, "alpha")
	if status != 0 || out != "" || errs != "" {
		t.Fatalf("status %d, out %q, err %q", status, out, errs)
	}
}

// TestR006KeysCheckUsageErrors: unreadable inputs and bad arguments are 2.
func TestR006KeysCheckUsageErrors(t *testing.T) {
	root := t.TempDir()
	cases := map[string][]string{
		"missing record":    {"keys", "check", "--root", root, "--record", filepath.Join(root, "none.yaml"), "--record-schema", keySchemaFile},
		"missing host file": {"keys", "check", "--root", root, "--record", committedRecord, "--record-schema", keySchemaFile, "--host-names", filepath.Join(root, "none.json")},
		"bad project":       {"keys", "check", "--root", root, "--record", committedRecord, "--record-schema", keySchemaFile, "a/b"},
		"unknown flag":      {"keys", "check", "--nope"},
	}
	for label, args := range cases {
		if status, _, _ := exec(t, args...); status != 2 {
			t.Errorf("%s: status %d, want 2", label, status)
		}
	}
	bad := writeFile(t, filepath.Join(root, "host.json"), `["not", "a", "map"]`)
	if status, _, _ := exec(t, "keys", "check", "--root", root, "--record", committedRecord, "--record-schema", keySchemaFile, "--host-names", bad); status != 2 {
		t.Errorf("host file of the wrong shape: status %d, want 2", status)
	}
}
