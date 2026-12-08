package main

import (
	"os"
	osexec "os/exec"
	"path/filepath"
	"strings"
	"testing"
)

// gitIn runs git in dir with a fixed identity and no signing, and returns its
// trimmed output.
func gitIn(t *testing.T, dir string, args ...string) string {
	t.Helper()
	full := append([]string{"-c", "user.name=t", "-c", "user.email=t@example.invalid",
		"-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main"}, args...)
	cmd := osexec.Command("git", full...)
	cmd.Dir = dir
	out, err := cmd.CombinedOutput()
	if err != nil {
		t.Fatalf("git %v: %v\n%s", args, err, out)
	}
	return strings.TrimSpace(string(out))
}

func writeRel(t *testing.T, root, rel, body string) {
	t.Helper()
	p := filepath.Join(root, filepath.FromSlash(rel))
	if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(p, []byte(body), 0o644); err != nil {
		t.Fatal(err)
	}
}

// changedRepo builds a repository with projects alpha and beta (each holding
// a platform.yaml), a folder "notes" without one, and shared code, committed
// once. It returns the root and the base commit.
func changedRepo(t *testing.T) (root, base string) {
	t.Helper()
	root = t.TempDir()
	gitIn(t, root, "init", "-q")
	writeDesc(t, root, "alpha", railway("alpha", ""))
	writeDesc(t, root, "beta", railway("beta", ""))
	writeRel(t, root, "notes/a.md", "x")
	writeRel(t, root, "shared/a.md", "x")
	writeRel(t, root, "platform/lib/go/a.go", "x")
	gitIn(t, root, "add", "-A")
	gitIn(t, root, "commit", "-q", "-m", "base")
	return root, gitIn(t, root, "rev-parse", "HEAD")
}

func commitChange(t *testing.T, root, rel string) string {
	t.Helper()
	writeRel(t, root, rel, "changed")
	gitIn(t, root, "add", "-A")
	gitIn(t, root, "commit", "-q", "-m", "change")
	return gitIn(t, root, "rev-parse", "HEAD")
}

// TestR004ChangedPrintsTouchedProjectsOnePerLine proves R-004: a change in one
// project's folder prints that project alone.
func TestR004ChangedPrintsTouchedProjectsOnePerLine(t *testing.T) {
	root, base := changedRepo(t)
	writeRel(t, root, "beta/x.txt", "1")
	writeRel(t, root, "alpha/x.txt", "1")
	gitIn(t, root, "add", "-A")
	gitIn(t, root, "commit", "-q", "-m", "two")
	head := gitIn(t, root, "rev-parse", "HEAD")
	status, out, errs := exec(t, "changed", "--root", root, "--base", base, "--head", head)
	if status != 0 || out != "alpha\nbeta\n" || errs != "" {
		t.Fatalf("status %d, out %q, err %q", status, out, errs)
	}
}

// TestR004ChangedJSONIsAnArrayForTheMatrix proves R-004: --json prints a
// JSON array, and an empty one when nothing is touched.
func TestR004ChangedJSONIsAnArrayForTheMatrix(t *testing.T) {
	root, base := changedRepo(t)
	head := commitChange(t, root, "alpha/y.txt")
	status, out, _ := exec(t, "changed", "--root", root, "--base", base, "--head", head, "--json")
	if status != 0 || out != `["alpha"]`+"\n" {
		t.Fatalf("status %d, out %q", status, out)
	}
	head2 := commitChange(t, root, "shared/b.md")
	status, out, _ = exec(t, "changed", "--root", root, "--base", head, "--head", head2, "--json")
	if status != 0 || out != "[]\n" {
		t.Fatalf("status %d, out %q", status, out)
	}
	status, out, _ = exec(t, "changed", "--root", root, "--base", head, "--head", head2)
	if status != 0 || out != "" {
		t.Fatalf("text form of nothing: status %d, out %q", status, out)
	}
}

// TestR004ChangedSharedCodeTouchesEveryProject proves R-004: a change under
// platform/lib/ touches every folder that holds a platform.yaml, and a folder
// without one is never listed.
func TestR004ChangedSharedCodeTouchesEveryProject(t *testing.T) {
	root, base := changedRepo(t)
	head := commitChange(t, root, "platform/lib/go/b.go")
	status, out, _ := exec(t, "changed", "--root", root, "--base", base, "--head", head)
	if status != 0 || out != "alpha\nbeta\n" {
		t.Fatalf("status %d, out %q", status, out)
	}
}

// TestR004ChangedAllZeroBaseTouchesEveryProject proves R-004: the base of a
// first push is all zeros, and then every project counts as touched.
func TestR004ChangedAllZeroBaseTouchesEveryProject(t *testing.T) {
	root, base := changedRepo(t)
	head := commitChange(t, root, "shared/c.md")
	_ = base
	zeros := strings.Repeat("0", 40)
	status, out, _ := exec(t, "changed", "--root", root, "--base", zeros, "--head", head, "--json")
	if status != 0 || out != `["alpha","beta"]`+"\n" {
		t.Fatalf("status %d, out %q", status, out)
	}
}

// TestR004ChangedRenameCountsBothSides proves R-004: moving a file out of a
// project touches that project as well as the one it moved into.
func TestR004ChangedRenameCountsBothSides(t *testing.T) {
	root, _ := changedRepo(t)
	writeRel(t, root, "alpha/moved.txt", "same content here\nsecond line\nthird line\n")
	gitIn(t, root, "add", "-A")
	gitIn(t, root, "commit", "-q", "-m", "add")
	before := gitIn(t, root, "rev-parse", "HEAD")
	gitIn(t, root, "mv", "alpha/moved.txt", "beta/moved.txt")
	gitIn(t, root, "commit", "-q", "-m", "move")
	head := gitIn(t, root, "rev-parse", "HEAD")
	status, out, _ := exec(t, "changed", "--root", root, "--base", before, "--head", head)
	if status != 0 || out != "alpha\nbeta\n" {
		t.Fatalf("status %d, out %q", status, out)
	}
}

// TestR004ChangedUnknownRefIsAnError proves R-004: a base that git cannot
// resolve fails the command instead of printing an empty list, which would
// skip every test.
func TestR004ChangedUnknownRefIsAnError(t *testing.T) {
	root, _ := changedRepo(t)
	status, out, errs := exec(t, "changed", "--root", root, "--base", "no-such-ref", "--head", "HEAD")
	if status == 0 || out != "" || !strings.Contains(errs, "platformctl changed") {
		t.Fatalf("status %d, out %q, err %q", status, out, errs)
	}
}

// TestR004ChangedNeedsBaseAndHead proves R-004: both refs are required.
func TestR004ChangedNeedsBaseAndHead(t *testing.T) {
	status, _, errs := exec(t, "changed", "--base", "x")
	if status != 2 || !strings.Contains(errs, "--head") {
		t.Fatalf("status %d, err %q", status, errs)
	}
}

// TestR083ChangedCountsBuildPaths proves R-004, R-005 and R-083 for a
// service built from the repository's root (ADR-0009, ADR-0010): a change
// under a project's build path touches that project, which Railway
// redeploys, and not the others.
func TestR083ChangedCountsBuildPaths(t *testing.T) {
	root, _ := changedRepo(t)
	writeRel(t, root, "tools/config/a.yaml", "x")
	writeDesc(t, root, "alpha", railway("alpha", "")+"build_paths:\n  - tools/config/**\n")
	writeRel(t, root, "alpha/Dockerfile", "FROM scratch\n")
	gitIn(t, root, "add", "-A")
	gitIn(t, root, "commit", "-q", "-m", "build paths")
	base := gitIn(t, root, "rev-parse", "HEAD")
	head := commitChange(t, root, "tools/config/b.yaml")
	status, out, _ := exec(t, "changed", "--root", root, "--base", base, "--head", head)
	if status != 0 || out != "alpha\n" {
		t.Fatalf("status %d, out %q", status, out)
	}
	next := commitChange(t, root, "tools/other.yaml")
	status, out, _ = exec(t, "changed", "--root", root, "--base", head, "--head", next)
	if status != 0 || out != "" {
		t.Fatalf("outside the build paths: status %d, out %q", status, out)
	}
}
