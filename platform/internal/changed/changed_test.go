package changed

import (
	"reflect"
	"slices"
	"testing"
)

var projects = []string{"platform", "ask-boris", "evals"}

func check(t *testing.T, paths, want []string) {
	t.Helper()
	got := Projects(paths, projects)
	if len(got) == 0 && len(want) == 0 {
		return
	}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("Projects(%v) = %v, want %v", paths, got, want)
	}
}

// TestR004ChangeInProjectFolderTouchesThatProject proves R-004: the tests run
// for the project whose folder changed, and only for it.
func TestR004ChangeInProjectFolderTouchesThatProject(t *testing.T) {
	check(t, []string{"ask-boris/app/main.py", "ask-boris/README.md"}, []string{"ask-boris"})
}

// TestR004ChangesInTwoProjectsTouchBothSorted proves R-004: the result is
// sorted and has no duplicates.
func TestR004ChangesInTwoProjectsTouchBothSorted(t *testing.T) {
	check(t, []string{"evals/a", "ask-boris/b", "evals/c"}, []string{"ask-boris", "evals"})
}

// TestR004ChangeInSharedCodeTouchesEveryProject proves R-004: shared code or
// the gate itself changed, so every project is tested.
func TestR004ChangeInSharedCodeTouchesEveryProject(t *testing.T) {
	every := []string{"ask-boris", "evals", "platform"}
	for _, p := range []string{
		"platform/lib/go/telemetry/telemetry.go",
		"platform/lib/python/pyproject.toml",
		"platform/cmd/platformctl/main.go",
		"platform/internal/changed/changed.go",
		"platform/contracts/c-001-project-description.md",
		"platform/go.mod",
		"platform/go.sum",
		"evals/harness/requirements.lock",
	} {
		t.Run(p, func(t *testing.T) { check(t, []string{p}, every) })
	}
}

// TestR004WorkflowChangesTouchPlatformOnly proves OQ-087: a change under
// .github/ (the gate's workflows, platform's actions) touches platform alone,
// whose tests check the workflows, and no other project's tests or eval run;
// with it in the same change, a project's own folder still touches that
// project.
func TestR004WorkflowChangesTouchPlatformOnly(t *testing.T) {
	for _, p := range []string{".github/workflows/gate.yml", ".github/workflows/release.yml", ".github/actions/setup-platformctl/action.yml"} {
		t.Run(p, func(t *testing.T) { check(t, []string{p}, []string{"platform"}) })
	}
	check(t, []string{".github/workflows/gate.yml", "ask-boris/app.py"}, []string{"ask-boris", "platform"})
	if got := Projects([]string{".github/workflows/gate.yml"}, []string{"ask-boris", "evals"}); len(got) != 0 {
		t.Errorf("without a platform project: %v", got)
	}
	if got := ProjectsWithBuildPaths([]string{"platform/config/models.yaml", ".github/workflows/gate.yml"}, projects,
		map[string][]string{"ask-boris": {"platform/config/**"}}); !slices.Equal(got, []string{"ask-boris", "platform"}) {
		t.Errorf("build paths with a workflow change: %v", got)
	}
}

// TestR004LookalikePathsAreNotShared proves R-004: a path that only starts
// like a shared one is not shared.
func TestR004LookalikePathsAreNotShared(t *testing.T) {
	check(t, []string{"platform/library/x", "platform/go.modx", "platform/libs/x"}, []string{"platform"})
	check(t, []string{".githubx/y"}, nil)
}

// TestR004PlatformDocsTouchOnlyPlatform proves R-004: platform's own docs are
// a change to platform alone.
func TestR004PlatformDocsTouchOnlyPlatform(t *testing.T) {
	check(t, []string{"platform/docs/design.md", "platform/SPEC.md"}, []string{"platform"})
}

// TestR004ChangeOutsideProjectsTouchesNone proves R-004: shared/ and a folder
// without a description touch no project, and so run no project tests.
func TestR004ChangeOutsideProjectsTouchesNone(t *testing.T) {
	check(t, []string{"shared/DECISIONS.md", "CLAUDE.md", "site/index.html", "README.md"}, nil)
}

// TestR004NoChangesTouchesNone proves R-004: an empty change touches nothing.
func TestR004NoChangesTouchesNone(t *testing.T) {
	check(t, nil, nil)
}

// TestR004AllReturnsEveryProjectSorted proves R-004: the "everything" answer
// used for a first push.
func TestR004AllReturnsEveryProjectSorted(t *testing.T) {
	got := All(projects)
	want := []string{"ask-boris", "evals", "platform"}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("All = %v, want %v", got, want)
	}
	if projects[0] != "platform" {
		t.Fatalf("All reordered its input: %v", projects)
	}
}

// TestR083BuildPathsTouchTheirProject proves R-004, R-005 and R-083 for a
// service built from the repository's root (ADR-0009, ADR-0010): a change
// under one of its build paths touches that project and no other, a file
// build path matches only itself, and a lookalike folder does not match.
func TestR083BuildPathsTouchTheirProject(t *testing.T) {
	projects := []string{"alpha", "beta", "platform"}
	build := map[string][]string{
		"alpha": {"platform/config/**", "tools/lock.txt"},
		"gone":  {"platform/config/**"},
	}
	for _, c := range []struct {
		path string
		want []string
	}{
		{"platform/config/models.yaml", []string{"alpha", "platform"}},
		{"platform/config/deep/x.yaml", []string{"alpha", "platform"}},
		{"tools/lock.txt", []string{"alpha"}},
		{"tools/lock.txt.bak", []string{}},
		{"platform/configs/x.yaml", []string{"platform"}},
		{"beta/a.go", []string{"beta"}},
	} {
		got := ProjectsWithBuildPaths([]string{c.path}, projects, build)
		if !slices.Equal(got, c.want) {
			t.Errorf("%s: got %v, want %v", c.path, got, c.want)
		}
	}
	if got := Projects([]string{"platform/config/models.yaml"}, projects); !slices.Equal(got, []string{"platform"}) {
		t.Errorf("without build paths: got %v", got)
	}
}
