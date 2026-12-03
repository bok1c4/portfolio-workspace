package main

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const schemaFile = "../../contracts/c-001-project-description.schema.json"
const examples = "../../contracts/examples/c-001"

func exec(t *testing.T, args ...string) (int, string, string) {
	t.Helper()
	var out, errb bytes.Buffer
	status := run(args, &out, &errb)
	return status, out.String(), errb.String()
}

func writeDesc(t *testing.T, root, project, body string) {
	t.Helper()
	dir := filepath.Join(root, project)
	if err := os.MkdirAll(dir, 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(dir, "platform.yaml"), []byte(body), 0o644); err != nil {
		t.Fatal(err)
	}
}

func railway(project, extra string) string {
	return "schema_version: 1\nproject: " + project + "\nservice: " + project +
		"\ntarget: railway\ntests: make test\nmemory_budget_mb: 64\n" + extra
}

// TestR001ValidateExitsZeroWithNothingToCheck proves R-001: a repository with
// no description has no problem; nothing is printed and the status is 0.
func TestR001ValidateExitsZeroWithNothingToCheck(t *testing.T) {
	root := t.TempDir()
	status, out, errs := exec(t, "validate", "--root", root, "--schema", schemaFile)
	if status != 0 || out != "" || errs != "" {
		t.Fatalf("status %d, out %q, err %q", status, out, errs)
	}
}

// TestR050ValidateExitsOneAndPrintsLine proves R-050: a refused description
// gives status 1 and one line "<path>: <message> (R-050)".
func TestR050ValidateExitsOneAndPrintsLine(t *testing.T) {
	root := t.TempDir()
	writeDesc(t, root, "alpha", railway("alpha", "always_on: true\n"))
	status, out, _ := exec(t, "validate", "--root", root, "--schema", schemaFile)
	if status != 1 {
		t.Fatalf("status %d", status)
	}
	if !strings.HasPrefix(out, "alpha/platform.yaml: ") || !strings.HasSuffix(strings.TrimSpace(out), "(R-050)") ||
		strings.Count(out, "\n") != 1 {
		t.Fatalf("unexpected output %q", out)
	}
}

// TestR001ValidateFileFlagIsRepeatable proves R-001: --file may be given
// twice and both files are checked.
func TestR001ValidateFileFlagIsRepeatable(t *testing.T) {
	root := t.TempDir()
	status, out, _ := exec(t, "validate", "--root", root, "--schema", schemaFile,
		"--file", filepath.Join(examples, "invalid-railway-database.yaml"),
		"--file", filepath.Join(examples, "invalid-unsupported-target.yaml"))
	if status != 1 || !strings.Contains(out, "(R-027)") || !strings.Contains(out, "(R-003)") {
		t.Fatalf("status %d, out:\n%s", status, out)
	}
}

// TestR001ValidateAcceptsProjectAfterFlags proves R-001: PROJECT arguments may
// follow or precede flags, and a missing named description is reported.
func TestR001ValidateAcceptsProjectAfterFlags(t *testing.T) {
	root := t.TempDir()
	status, out, _ := exec(t, "validate", "ghost", "--root", root, "--schema", schemaFile)
	if status != 1 || !strings.Contains(out, "description is missing (R-001)") {
		t.Fatalf("status %d, out %q", status, out)
	}
}

// TestR001UsageErrorsExitTwo proves R-001's usage contract: an unknown flag,
// an unknown command, no command and a bad project name all give status 2.
func TestR001UsageErrorsExitTwo(t *testing.T) {
	for _, args := range [][]string{
		{},
		{"nonsense"},
		{"railway"},
		{"validate", "--bogus"},
		{"validate", "../escape", "--schema", schemaFile, "--root", t.TempDir()},
		{"validate", "--root", t.TempDir(), "--schema", "/no/such/schema.json"},
		{"railway", "plan", "--bogus"},
	} {
		if status, _, _ := exec(t, args...); status != 2 {
			t.Errorf("%v: status %d, want 2", args, status)
		}
	}
}

// TestR035ValidateShowsSum proves R-035: the sum over the repository is
// shown and the status is 1.
func TestR035ValidateShowsSum(t *testing.T) {
	root := t.TempDir()
	writeDesc(t, root, "alpha", strings.Replace(railway("alpha", ""), "64", "300", 1))
	writeDesc(t, root, "beta", strings.Replace(railway("beta", ""), "64", "300", 1))
	status, out, _ := exec(t, "validate", "--root", root, "--schema", schemaFile)
	if status != 1 || !strings.Contains(out, "600 MB") || !strings.Contains(out, "(R-035)") {
		t.Fatalf("status %d, out %q", status, out)
	}
}

// TestR026PlanPrintsSleepingOn proves R-026: the plan the owner follows says
// sleeping is on.
func TestR026PlanPrintsSleepingOn(t *testing.T) {
	root := t.TempDir()
	writeDesc(t, root, "alpha", railway("alpha", ""))
	status, out, _ := exec(t, "railway", "plan", "--root", root, "--schema", schemaFile)
	if status != 0 || !strings.Contains(out, "sleeping:       on") || !strings.Contains(out, "alpha/**") {
		t.Fatalf("status %d, out:\n%s", status, out)
	}
}

// TestR026PlanJSON proves R-026 for machines: --json prints an array whose
// entries say sleeping true.
func TestR026PlanJSON(t *testing.T) {
	root := t.TempDir()
	writeDesc(t, root, "alpha", railway("alpha", ""))
	status, out, _ := exec(t, "railway", "plan", "--json", "--root", root, "--schema", schemaFile)
	var got []map[string]any
	if err := json.Unmarshal([]byte(out), &got); err != nil || status != 0 {
		t.Fatalf("status %d, err %v, out %q", status, err, out)
	}
	if len(got) != 1 || got[0]["sleeping"] != true {
		t.Fatalf("got %v", got)
	}
}

// TestR027PlanRefusesInvalidDescription proves R-027 and R-001: a description
// that fails validation gets no plan, and the problem is on stderr.
func TestR027PlanRefusesInvalidDescription(t *testing.T) {
	root := t.TempDir()
	writeDesc(t, root, "alpha", railway("alpha", "database: true\n"))
	status, out, errs := exec(t, "railway", "plan", "--root", root, "--schema", schemaFile)
	if status != 1 || out != "" || !strings.Contains(errs, "(R-027)") {
		t.Fatalf("status %d, out %q, err %q", status, out, errs)
	}
}

// TestR026PlanProjectFilter proves R-026: naming a project prints only its
// plan.
func TestR026PlanProjectFilter(t *testing.T) {
	root := t.TempDir()
	writeDesc(t, root, "alpha", railway("alpha", ""))
	writeDesc(t, root, "beta", railway("beta", ""))
	status, out, _ := exec(t, "railway", "plan", "beta", "--root", root, "--schema", schemaFile)
	if status != 0 || strings.Contains(out, "alpha") || !strings.Contains(out, "beta") {
		t.Fatalf("status %d, out:\n%s", status, out)
	}
}
