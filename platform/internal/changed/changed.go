// Package changed decides which projects a change touches (R-004: the gate runs
// each touched project's tests). It works on a list of changed paths and a
// list of projects, so it needs no git; the git call is in platformctl.
package changed

import (
	"sort"
	"strings"
)

// sharedPrefixes are folders whose change touches every project: shared code
// or the gate itself.
var sharedPrefixes = []string{
	"platform/lib/",
	"platform/cmd/",
	"platform/internal/",
	"platform/contracts/",
	".github/",
}

// sharedFiles are single files whose change touches every project. The
// harness's lock is one: a project's test command may install from it
// (C005-10), so a change to it can break tests outside `evals/`.
var sharedFiles = []string{"platform/go.mod", "platform/go.sum", "evals/harness/requirements.lock"}

func isShared(path string) bool {
	for _, f := range sharedFiles {
		if path == f {
			return true
		}
	}
	for _, p := range sharedPrefixes {
		if strings.HasPrefix(path, p) {
			return true
		}
	}
	return false
}

// Projects returns, sorted and without duplicates, the projects that the
// changed paths touch. Paths use forward slashes and are relative to the
// repository root. A path under <project>/ touches that project; a shared
// path touches every project; any other path touches none.
func Projects(paths, projects []string) []string {
	known := map[string]bool{}
	for _, p := range projects {
		known[p] = true
	}
	hit := map[string]bool{}
	for _, path := range paths {
		path = strings.TrimPrefix(path, "./")
		if isShared(path) {
			return All(projects)
		}
		if i := strings.IndexByte(path, '/'); i > 0 && known[path[:i]] {
			hit[path[:i]] = true
		}
	}
	return sortedKeys(hit)
}

// All returns every project, sorted and without duplicates. The input is not
// changed.
func All(projects []string) []string {
	set := map[string]bool{}
	for _, p := range projects {
		set[p] = true
	}
	return sortedKeys(set)
}

func sortedKeys(m map[string]bool) []string {
	out := make([]string, 0, len(m))
	for k := range m {
		out = append(out, k)
	}
	sort.Strings(out)
	return out
}
