package main

import (
	"path/filepath"
	"strings"
	"testing"
)

// runDesc writes a valid Railway description for project with the given test
// command and, when evals is not empty, an evals command.
func runDesc(t *testing.T, root, project, tests, evals string) {
	t.Helper()
	body := "schema_version: 1\nproject: " + project + "\nservice: " + project +
		"\ntarget: railway\nmemory_budget_mb: 32\ntests: '" + tests + "'\n"
	if evals != "" {
		body += "evals: '" + evals + "'\n"
	}
	writeDesc(t, root, project, body)
}

func runCmd(t *testing.T, what, root, project string) (int, string, string) {
	t.Helper()
	return exec(t, "run", what, project, "--root", root, "--schema", schemaFile)
}

// TestR004RunTestsExitsWithTheCommandStatus proves R-004: the project's test
// command decides the status, so a failing run fails the gate.
func TestR004RunTestsExitsWithTheCommandStatus(t *testing.T) {
	for _, c := range []struct {
		cmd  string
		want int
	}{{"true", 0}, {"false", 1}, {"exit 3", 3}} {
		root := t.TempDir()
		runDesc(t, root, "alpha", c.cmd, "")
		if status, _, _ := runCmd(t, "tests", root, "alpha"); status != c.want {
			t.Errorf("tests %q: status %d, want %d", c.cmd, status, c.want)
		}
	}
}

// TestR004RunTestsStreamsOutputFromTheProjectFolder proves R-004: the command
// runs with the project's folder as its working directory, and both of its
// output streams reach the caller.
func TestR004RunTestsStreamsOutputFromTheProjectFolder(t *testing.T) {
	root := t.TempDir()
	runDesc(t, root, "alpha", "pwd; echo to-stderr >&2", "")
	status, out, errs := runCmd(t, "tests", root, "alpha")
	want, err := filepath.EvalSymlinks(filepath.Join(root, "alpha"))
	if err != nil {
		t.Fatal(err)
	}
	if status != 0 || strings.TrimSpace(out) != want || !strings.Contains(errs, "to-stderr") {
		t.Fatalf("status %d, out %q, err %q, want dir %q", status, out, errs, want)
	}
}

// TestR004RunTestsMissingDescriptionFails proves R-004: a project with no
// description has no test command, which is a failure and not a pass.
func TestR004RunTestsMissingDescriptionFails(t *testing.T) {
	root := t.TempDir()
	status, out, _ := runCmd(t, "tests", root, "ghost")
	if status != 1 || !strings.Contains(out, "description is missing") {
		t.Fatalf("status %d, out %q", status, out)
	}
}

// TestR004RunTestsRefusesAPathAsProject proves R-004: PROJECT is a folder
// name, never a path that could leave the repository.
func TestR004RunTestsRefusesAPathAsProject(t *testing.T) {
	root := t.TempDir()
	status, _, errs := exec(t, "run", "tests", "../x", "--root", root, "--schema", schemaFile)
	if status != 2 || !strings.Contains(errs, "not a project name") {
		t.Fatalf("status %d, err %q", status, errs)
	}
}

// TestR004RunTestsNeedsExactlyOneProject proves R-004: usage error without one.
func TestR004RunTestsNeedsExactlyOneProject(t *testing.T) {
	root := t.TempDir()
	status, _, _ := exec(t, "run", "tests", "--root", root, "--schema", schemaFile)
	if status != 2 {
		t.Fatalf("status %d", status)
	}
}

// TestR005RunEvalsExitsWithTheCommandStatus proves R-005: a failing eval
// command fails the run with its status.
func TestR005RunEvalsExitsWithTheCommandStatus(t *testing.T) {
	for _, c := range []struct {
		cmd  string
		want int
	}{{"true", 0}, {"false", 1}, {"exit 3", 3}} {
		root := t.TempDir()
		runDesc(t, root, "alpha", "true", c.cmd)
		if status, _, _ := runCmd(t, "evals", root, "alpha"); status != c.want {
			t.Errorf("evals %q: status %d, want %d", c.cmd, status, c.want)
		}
	}
}

// TestR005RunEvalsWithNoEvalSetDoesNotBlock proves R-005: a project with no
// eval set prints that it has none and exits 0.
func TestR005RunEvalsWithNoEvalSetDoesNotBlock(t *testing.T) {
	root := t.TempDir()
	runDesc(t, root, "alpha", "false", "")
	status, out, _ := runCmd(t, "evals", root, "alpha")
	if status != 0 || !strings.Contains(out, "alpha has no eval set") {
		t.Fatalf("status %d, out %q", status, out)
	}
}

// TestR005RunEvalsInvalidDescriptionBlocks proves R-005: a description that
// cannot be read is never taken for "no eval set".
func TestR005RunEvalsInvalidDescriptionBlocks(t *testing.T) {
	root := t.TempDir()
	writeDesc(t, root, "alpha", "schema_version: 1\n")
	status, _, _ := runCmd(t, "evals", root, "alpha")
	if status != 1 {
		t.Fatalf("status %d", status)
	}
}

// TestR005HasCommandSaysWhetherAnEvalSetIsNamed proves R-005 for the gate's
// eval job: it can ask whether a project names an eval command without
// running anything, so no key is handed to a project that has none.
func TestR005HasCommandSaysWhetherAnEvalSetIsNamed(t *testing.T) {
	root := t.TempDir()
	runDesc(t, root, "alpha", "true", "exit 7")
	runDesc(t, root, "beta", "exit 7", "")
	for _, c := range []struct{ what, project, want string }{
		{"evals", "alpha", "true"}, {"evals", "beta", "false"}, {"tests", "beta", "true"},
	} {
		status, out, _ := exec(t, "run", c.what, c.project, "--has-command", "--root", root, "--schema", schemaFile)
		if status != 0 || strings.TrimSpace(out) != c.want {
			t.Errorf("%s %s --has-command: status %d, output %q, want 0 and %q", c.what, c.project, status, out, c.want)
		}
	}
}
