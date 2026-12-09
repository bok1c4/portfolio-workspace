// Package changed decides which projects a change touches (R-004: the gate runs
// each touched project's tests). It works on a list of changed paths and a
// list of projects, so it needs no git; the git call is in platformctl.
package changed

import (
	"sort"
	"strings"
)

// sharedPrefixes are folders whose change touches every project: shared code
// a project's service, tests or eval run is built from.
var sharedPrefixes = []string{
	"platform/lib/",
	"platform/cmd/",
	"platform/internal/",
	"platform/contracts/",
}

// platformPrefixes are folders outside platform/ whose change touches
// platform alone: `.github/`, which platform owns (D-055). A change to the
// workflows is checked by platform's own tests (internal/gateworkflow) and
// does not start every project's eval run; on 2026-12-08 seven of
// ask-boris's seventeen eval runs came from workflow-only merges and used
// up development's daily share (owner, 2026-12-09, through ask-boris; OQ-087).
// A project's own folder or build paths still touch it as before.
var platformPrefixes = []string{".github/"}

// owner is the project a platformPrefixes path belongs to.
const owner = "platform"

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
	return ProjectsWithBuildPaths(paths, projects, nil)
}

// ProjectsWithBuildPaths is Projects, where a path that matches one of a
// project's build paths (C-001 `build_paths`, ADR-0009) also touches that
// project: Railway redeploys its service on such a change, so its tests,
// eval run and release must run for it (R-004, R-005, R-083; ADR-0010).
// A build path is a file, or a folder followed by `/**`.
func ProjectsWithBuildPaths(paths, projects []string, buildPaths map[string][]string) []string {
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
		for _, p := range platformPrefixes {
			if strings.HasPrefix(path, p) && known[owner] {
				hit[owner] = true
			}
		}
		if i := strings.IndexByte(path, '/'); i > 0 && known[path[:i]] {
			hit[path[:i]] = true
		}
		for project, patterns := range buildPaths {
			if !known[project] {
				continue
			}
			for _, pattern := range patterns {
				if matchesBuildPath(path, pattern) {
					hit[project] = true
				}
			}
		}
	}
	return sortedKeys(hit)
}

// matchesBuildPath reports whether path is the file pattern names, or lies
// under the folder of a pattern that ends in `/**`.
func matchesBuildPath(path, pattern string) bool {
	if dir, ok := strings.CutSuffix(pattern, "/**"); ok {
		return strings.HasPrefix(path, dir+"/")
	}
	return path == pattern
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
