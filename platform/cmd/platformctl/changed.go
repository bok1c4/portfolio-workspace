package main

import (
	"bytes"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"os"
	osexec "os/exec"
	"path/filepath"
	"strings"

	"github.com/bok1c4/portfolio-workspace/platform/internal/changed"
	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
	"gopkg.in/yaml.v3"
)

func init() { register("changed", runChanged) }

// repoRoot returns root, or the folder holding .git found upwards from the
// working directory when root is empty.
func repoRoot(root string) (string, error) {
	if root != "" {
		return root, nil
	}
	wd, err := os.Getwd()
	if err != nil {
		return "", err
	}
	return description.FindRoot(wd)
}

// projectFolders lists the root-level folders that hold a platform.yaml.
func projectFolders(root string) ([]string, error) {
	entries, err := os.ReadDir(root)
	if err != nil {
		return nil, fmt.Errorf("cannot read the repository root: %w", err)
	}
	var out []string
	for _, e := range entries {
		name := e.Name()
		if strings.HasPrefix(name, ".") || !e.IsDir() {
			continue
		}
		if _, err := os.Stat(filepath.Join(root, name, description.FileName)); err == nil {
			out = append(out, name)
		}
	}
	return out, nil
}

// buildPaths reads each project's `build_paths` (C-001, ADR-0009), so that a
// change under one touches that project (ADR-0010). Only that field is read,
// without the schema: whether a description is valid is the `checks` job's
// question. A description that cannot be read is named on stderr and counts
// with no build paths; its own folder still touches it, and `checks` fails.
func buildPaths(root string, projects []string, stderr io.Writer) map[string][]string {
	out := map[string][]string{}
	for _, project := range projects {
		raw, err := os.ReadFile(filepath.Join(root, project, description.FileName))
		if err != nil {
			fmt.Fprintf(stderr, "platformctl changed: %s: cannot read the description: %v\n", project, err)
			continue
		}
		var d struct {
			BuildPaths []string `yaml:"build_paths"`
		}
		if err := yaml.Unmarshal(raw, &d); err != nil {
			fmt.Fprintf(stderr, "platformctl changed: %s: cannot read build_paths: %v\n", project, err)
			continue
		}
		if len(d.BuildPaths) > 0 {
			out[project] = d.BuildPaths
		}
	}
	return out
}

// isAllZeros reports whether ref is the null commit id git and GitHub use for
// "nothing before", as in the first push of a branch.
func isAllZeros(ref string) bool {
	return ref != "" && strings.Trim(ref, "0") == ""
}

// gitChangedPaths returns the paths that differ between base and head,
// measured from their merge base (the way a pull request shows a change). Both
// sides of a rename are listed.
func gitChangedPaths(root, base, head string) ([]string, error) {
	for _, ref := range []string{base, head} {
		if strings.HasPrefix(ref, "-") {
			return nil, fmt.Errorf("%q is not a git ref", ref)
		}
	}
	cmd := osexec.Command("git", "-C", root, "diff", "--name-only", "--no-renames", "-z", base+"..."+head, "--")
	var out, errb bytes.Buffer
	cmd.Stdout, cmd.Stderr = &out, &errb
	if err := cmd.Run(); err != nil {
		return nil, fmt.Errorf("git diff %s...%s failed: %s", base, head, strings.TrimSpace(errb.String()))
	}
	var paths []string
	for _, p := range strings.Split(out.String(), "\x00") {
		if p != "" {
			paths = append(paths, p)
		}
	}
	return paths, nil
}

// runChanged implements `platformctl changed`: the projects a change touches
// (R-004), one per line or as a JSON array for a workflow matrix. A change
// under a project's `build_paths` touches it too (ADR-0010). A base of
// all zeros, as on the first push of a branch, counts every project as touched.
func runChanged(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("changed", flag.ContinueOnError)
	fs.SetOutput(stderr)
	fs.Usage = func() {
		fmt.Fprintln(stderr, "usage: platformctl changed --base REF --head REF [--root DIR] [--json]")
		fs.PrintDefaults()
	}
	var base, head, root string
	var asJSON bool
	fs.StringVar(&base, "base", "", "git ref or commit the change starts from")
	fs.StringVar(&head, "head", "", "git ref or commit the change ends at")
	fs.StringVar(&root, "root", "", "repository root (default: the folder holding .git, found upwards from the working directory)")
	fs.BoolVar(&asJSON, "json", false, "print a JSON array instead of one project per line")
	rest, status, ok := parseInterleaved(fs, args)
	if !ok {
		return status
	}
	fail := func(code int, err error) int {
		fmt.Fprintln(stderr, "platformctl changed:", err)
		return code
	}
	if len(rest) > 0 {
		return fail(exitUsage, fmt.Errorf("unexpected argument %q", rest[0]))
	}
	if base == "" || head == "" {
		return fail(exitUsage, fmt.Errorf("--base and --head are both required (--head is missing or --base is missing)"))
	}
	root, err := repoRoot(root)
	if err != nil {
		return fail(exitUsage, err)
	}
	projects, err := projectFolders(root)
	if err != nil {
		return fail(exitUsage, err)
	}
	var touched []string
	if isAllZeros(base) {
		touched = changed.All(projects)
	} else {
		paths, err := gitChangedPaths(root, base, head)
		if err != nil {
			return fail(exitUsage, err)
		}
		touched = changed.ProjectsWithBuildPaths(paths, projects, buildPaths(root, projects, stderr))
	}
	if asJSON {
		if touched == nil {
			touched = []string{}
		}
		raw, err := json.Marshal(touched)
		if err != nil {
			return fail(exitProblems, err)
		}
		fmt.Fprintf(stdout, "%s\n", raw)
		return exitOK
	}
	for _, p := range touched {
		fmt.Fprintln(stdout, p)
	}
	return exitOK
}
