package description

import (
	"os"
	"path/filepath"
	"sort"
	"strings"
	"testing"
)

const schemaPath = "../../contracts/c-001-project-description.schema.json"
const examplesDir = "../../contracts/examples/c-001"

func loadSchema(t *testing.T) *Schema {
	t.Helper()
	s, err := LoadSchema(schemaPath)
	if err != nil {
		t.Fatal(err)
	}
	return s
}

// write creates root/rel with content, creating parent folders.
func write(t *testing.T, root, rel, content string) string {
	t.Helper()
	full := filepath.Join(root, filepath.FromSlash(rel))
	if err := os.MkdirAll(filepath.Dir(full), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(full, []byte(content), 0o644); err != nil {
		t.Fatal(err)
	}
	return full
}

// railwayYAML builds a Railway description with the given budget line and
// extra lines (each already a full YAML line).
func railwayYAML(project string, budget int, extra ...string) string {
	lines := []string{
		"schema_version: 1",
		"project: " + project,
		"service: " + project,
		"target: railway",
		"tests: make test",
	}
	if budget > 0 {
		lines = append(lines, "memory_budget_mb: "+itoa(budget))
	}
	lines = append(lines, extra...)
	return strings.Join(lines, "\n") + "\n"
}

func vercelYAML(project string, extra ...string) string {
	lines := []string{
		"schema_version: 1",
		"project: " + project,
		"service: " + project,
		"target: vercel",
		"tests: npm test",
	}
	lines = append(lines, extra...)
	return strings.Join(lines, "\n") + "\n"
}

func noneYAML(project string, extra ...string) string {
	lines := []string{
		"schema_version: 1",
		"project: " + project,
		"service: " + project,
		"target: none",
		"tests: sh bin/test.sh",
	}
	lines = append(lines, extra...)
	return strings.Join(lines, "\n") + "\n"
}

func itoa(n int) string {
	if n == 0 {
		return "0"
	}
	var b []byte
	for n > 0 {
		b = append([]byte{byte('0' + n%10)}, b...)
		n /= 10
	}
	return string(b)
}

// problems runs Check over root and returns the problem lines.
func check(t *testing.T, root string, o Options) Result {
	t.Helper()
	o.Root = root
	res, err := Check(loadSchema(t), o)
	if err != nil {
		t.Fatal(err)
	}
	return res
}

func lines(ps []Problem) []string {
	var out []string
	for _, p := range ps {
		out = append(out, p.String())
	}
	return out
}

// hasProblem reports whether some problem mentions every fragment and the rule.
func hasProblem(ps []Problem, rule string, fragments ...string) bool {
outer:
	for _, p := range ps {
		if p.Rule != rule {
			continue
		}
		for _, f := range fragments {
			if !strings.Contains(p.Message, f) {
				continue outer
			}
		}
		return true
	}
	return false
}

// TestR001MissingDescriptionIsReported proves R-001: a named project with no
// platform.yaml fails and the message says the description is missing.
func TestR001MissingDescriptionIsReported(t *testing.T) {
	root := t.TempDir()
	if err := os.Mkdir(filepath.Join(root, "ghost"), 0o755); err != nil {
		t.Fatal(err)
	}
	res := check(t, root, Options{Projects: []string{"ghost"}})
	if !hasProblem(res.Problems, "R-001", "description is missing") {
		t.Fatalf("want a missing-description problem, got %v", lines(res.Problems))
	}
	if !strings.HasPrefix(res.Problems[0].String(), "ghost/platform.yaml: ") {
		t.Errorf("line should start with the path: %q", res.Problems[0])
	}
}

// TestR001ValidDescriptionIsAccepted proves R-001: a valid description in
// its own folder gives no problem.
func TestR001ValidDescriptionIsAccepted(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 64))
	res := check(t, root, Options{})
	if len(res.Problems) != 0 {
		t.Fatalf("want no problems, got %v", lines(res.Problems))
	}
	if len(res.Descriptions) != 1 || res.Descriptions[0].Desc.Project != "alpha" {
		t.Fatalf("want alpha in the result, got %+v", res.Descriptions)
	}
}

// TestR001EmptyDescriptionIsReported proves R-001: an empty file is reported
// as empty or not a mapping.
func TestR001EmptyDescriptionIsReported(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", "# nothing here\n")
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-001", "empty") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR001InvalidYAMLIsReported proves R-001: a file that is not YAML at all
// is reported, not a crash.
func TestR001InvalidYAMLIsReported(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", "project: [unclosed\n")
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-001", "not valid YAML") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR001SchemaFailureNamesField proves R-001: a schema failure names the
// field that is wrong.
func TestR001SchemaFailureNamesField(t *testing.T) {
	cases := []struct {
		name, yaml, field string
	}{
		{"missing required", "schema_version: 1\nproject: alpha\nservice: alpha\ntarget: railway\nmemory_budget_mb: 8\n", "tests"},
		{"unknown field", railwayYAML("alpha", 8, "watch_paths:", "  - alpha/"), "watch_paths"},
		{"wrong type", "schema_version: 1\nproject: alpha\nservice: alpha\ntarget: railway\ntests: make test\nmemory_budget_mb: lots\n", "memory_budget_mb"},
		{"bad key name", railwayYAML("alpha", 8, "keys:", "  - lower_case"), "keys"},
		{"bad version", strings.Replace(railwayYAML("alpha", 8), "schema_version: 1", "schema_version: 2", 1), "schema_version"},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			root := t.TempDir()
			write(t, root, "alpha/platform.yaml", c.yaml)
			res := check(t, root, Options{})
			if !hasProblem(res.Problems, "R-001", c.field) {
				t.Fatalf("want a problem naming %q, got %v", c.field, lines(res.Problems))
			}
		})
	}
}

// TestR001TwoProblemsInOneFileAreBothReported proves R-001: a description
// with two schema problems gets two lines, not only the first.
func TestR001TwoProblemsInOneFileAreBothReported(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", "schema_version: 1\nproject: alpha\nservice: alpha\ntarget: railway\nmemory_budget_mb: 8\nwatch_paths: []\n")
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-001", "tests") || !hasProblem(res.Problems, "R-001", "watch_paths") {
		t.Fatalf("want both tests and watch_paths reported, got %v", lines(res.Problems))
	}
}

// TestR001ProjectMustEqualFolder proves R-001: a discovered description whose
// project differs from its folder is refused, naming both.
func TestR001ProjectMustEqualFolder(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("beta", 8))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-001", "project", "beta", "alpha") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR001FileDoesNotNeedFolderMatch proves R-001: a description given with
// --file is not compared with its folder.
func TestR001FileDoesNotNeedFolderMatch(t *testing.T) {
	root := t.TempDir()
	f := write(t, root, "elsewhere/x.yaml", railwayYAML("beta", 8))
	res := check(t, root, Options{Files: []string{f}})
	if len(res.Problems) != 0 {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR001MissingFileIsReported proves R-001: a --file that does not exist is
// reported as missing.
func TestR001MissingFileIsReported(t *testing.T) {
	root := t.TempDir()
	res := check(t, root, Options{Files: []string{filepath.Join(root, "nope.yaml")}})
	if !hasProblem(res.Problems, "R-001", "description is missing") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR001DiscoveryOnlyLooksOneLevelDown proves R-001: only
// <folder>/platform.yaml directly under the root is discovered.
func TestR001DiscoveryOnlyLooksOneLevelDown(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 8))
	write(t, root, "alpha/sub/platform.yaml", "garbage: [")
	write(t, root, ".hidden/platform.yaml", "garbage: [")
	write(t, root, "platform.yaml", "garbage: [")
	res := check(t, root, Options{})
	if len(res.Problems) != 0 || len(res.Descriptions) != 1 {
		t.Fatalf("problems %v, descriptions %d", lines(res.Problems), len(res.Descriptions))
	}
}

// TestR001ProjectArgumentLimitsReport proves R-001: with PROJECT arguments
// only those projects are reported on.
func TestR001ProjectArgumentLimitsReport(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 8))
	write(t, root, "beta/platform.yaml", railwayYAML("beta", 8, "always_on: true"))
	res := check(t, root, Options{Projects: []string{"alpha"}})
	if len(res.Problems) != 0 {
		t.Fatalf("beta's problem leaked: %v", lines(res.Problems))
	}
	res = check(t, root, Options{})
	if len(res.Problems) != 1 {
		t.Fatalf("want beta's problem, got %v", lines(res.Problems))
	}
}

// TestR001ProblemsAreSorted proves R-001: output lines come out sorted.
func TestR001ProblemsAreSorted(t *testing.T) {
	root := t.TempDir()
	write(t, root, "zeta/platform.yaml", railwayYAML("zeta", 8, "always_on: true"))
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 8, "always_on: true", "database: true"))
	res := check(t, root, Options{})
	got := lines(res.Problems)
	if len(got) != 3 || !sort.StringsAreSorted(got) {
		t.Fatalf("want 3 sorted lines, got %v", got)
	}
}

// TestR003UnsupportedTargetIsReported proves R-003: a target other than
// railway or vercel is reported as unsupported, naming the value and the
// supported ones (read from the schema).
func TestR003UnsupportedTargetIsReported(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", strings.Replace(railwayYAML("alpha", 8), "target: railway", "target: sample-cloud", 1))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-003", "target", "sample-cloud", "unsupported", "railway", "vercel") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR003S15TargetNoneIsAccepted proves R-003 as amended by S-15: a
// project that deploys nothing, with tests and an eval command, is valid.
func TestR003S15TargetNoneIsAccepted(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", noneYAML("alpha", "evals: sh bin/run-evals.sh set.yaml"))
	res := check(t, root, Options{})
	if len(res.Problems) != 0 || len(res.Descriptions) != 1 || res.Descriptions[0].Desc.Target != TargetNone {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR003S15TargetNoneRefusesWhatOnlyADeployedServiceHas proves S-15: each
// field that only a deployed service uses is refused with target none, and
// every one is reported.
func TestR003S15TargetNoneRefusesWhatOnlyADeployedServiceHas(t *testing.T) {
	cases := map[string]string{
		"always_on":        "always_on: true",
		"volumes":          "volumes: [/data]",
		"database":         "database: true",
		"memory_budget_mb": "memory_budget_mb: 64",
		"keys":             "keys: [SOME_KEY]",
	}
	for field, line := range cases {
		t.Run(field, func(t *testing.T) {
			root := t.TempDir()
			write(t, root, "alpha/platform.yaml", noneYAML("alpha", line))
			res := check(t, root, Options{})
			if !hasProblem(res.Problems, "R-003", field, "target none") {
				t.Fatalf("got %v", lines(res.Problems))
			}
		})
	}
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", noneYAML("alpha", "always_on: true", "memory_budget_mb: 64"))
	if res := check(t, root, Options{}); len(res.Problems) != 2 {
		t.Fatalf("both problems must be reported, got %v", lines(res.Problems))
	}
}

// TestR003S15FalseAndEmptyAreAcceptedWithTargetNone: absent, false and empty
// mean "asks for nothing" and pass.
func TestR003S15FalseAndEmptyAreAcceptedWithTargetNone(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", noneYAML("alpha", "always_on: false", "database: false", "volumes: []", "keys: []"))
	if res := check(t, root, Options{}); len(res.Problems) != 0 {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// rootBuild writes a Railway description with build_paths and, unless
// told not to, the files the paths and the Dockerfile name.
func rootBuild(t *testing.T, root string, paths []string, withFiles bool) {
	t.Helper()
	lines := []string{"build_paths:"}
	for _, p := range paths {
		lines = append(lines, "  - "+p)
	}
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 64, lines...))
	if withFiles {
		write(t, root, "alpha/Dockerfile", "FROM scratch\n")
		write(t, root, "platform/lib/python/x.py", "\n")
		write(t, root, "evals/harness/requirements.lock", "\n")
	}
}

// TestR001BuildPathsThatExistAreAccepted proves ADR-0009: a Railway
// description with build_paths, whose paths and Dockerfile exist, is valid.
func TestR001BuildPathsThatExistAreAccepted(t *testing.T) {
	root := t.TempDir()
	rootBuild(t, root, []string{"platform/lib/python/**", "evals/harness/requirements.lock"}, true)
	if res := check(t, root, Options{}); len(res.Problems) != 0 {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR001BuildPathsMustExist proves ADR-0009: a path that names nothing,
// and a missing Dockerfile, are each reported.
func TestR001BuildPathsMustExist(t *testing.T) {
	root := t.TempDir()
	rootBuild(t, root, []string{"platform/lib/python/**", "nowhere/**"}, false)
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-001", "nowhere/**", "names nothing") ||
		!hasProblem(res.Problems, "R-001", "alpha/Dockerfile does not exist") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR001BuildPathsStayInTheRepository proves ADR-0009: `..` is refused by
// the tool, and a leading `/` or a `**` that is not last by the schema.
func TestR001BuildPathsStayInTheRepository(t *testing.T) {
	root := t.TempDir()
	rootBuild(t, root, []string{"platform/../../etc/**"}, true)
	if res := check(t, root, Options{}); !hasProblem(res.Problems, "R-001", "no `.` or `..` parts") {
		t.Fatalf("got %v", lines(res.Problems))
	}
	for _, bad := range []string{"/platform/lib/**", "platform/**/lib", "platform/*"} {
		root := t.TempDir()
		rootBuild(t, root, []string{bad}, true)
		if res := check(t, root, Options{}); !hasProblem(res.Problems, "R-001", "build_paths") {
			t.Errorf("%q: got %v", bad, lines(res.Problems))
		}
	}
}

// TestR003BuildPathsOnlyOnRailway proves ADR-0009 with R-003: the field is
// not applicable to Vercel and refused with the target none.
func TestR003BuildPathsOnlyOnRailway(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", vercelYAML("alpha", "build_paths: [platform/lib/python/**]"))
	write(t, root, "beta/platform.yaml", noneYAML("beta", "build_paths: [platform/lib/python/**]"))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-003", "build_paths is not applicable to Vercel") ||
		!hasProblem(res.Problems, "R-003", "build_paths is not applicable to a project with target none") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR083ReleaseIsAcceptedOnRailway proves R-083 (ADR-0010): a Railway
// description may name a release command, and the description carries it.
func TestR083ReleaseIsAcceptedOnRailway(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 8)+"release: sh scripts/release.sh\n")
	res := check(t, root, Options{})
	if len(res.Problems) != 0 || len(res.Descriptions) != 1 || res.Descriptions[0].Desc.Release != "sh scripts/release.sh" {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR083ReleaseOnlyOnRailway proves R-083 (ADR-0010): `release` is refused
// on Vercel and with target none, naming the field.
func TestR083ReleaseOnlyOnRailway(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", vercelYAML("alpha", "release: sh scripts/release.sh"))
	write(t, root, "beta/platform.yaml", noneYAML("beta", "release: sh scripts/release.sh"))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-083", "release is not applicable to Vercel") ||
		!hasProblem(res.Problems, "R-083", "release is not applicable to a project with target none") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR083BlankReleaseIsRefused proves R-083 with the schema: a blank
// release command is not taken for "no release".
func TestR083BlankReleaseIsRefused(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 8)+"release: '  '\n")
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-001", "release") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR003VercelRefusesAlwaysOn proves R-003 (S-5): always_on true on Vercel
// is refused as not applicable to Vercel.
func TestR003VercelRefusesAlwaysOn(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", vercelYAML("alpha", "always_on: true"))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-003", "always_on", "not applicable to Vercel") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR003VercelRefusesVolume proves R-003 (S-5): a stored volume on Vercel is
// refused as not applicable to Vercel.
func TestR003VercelRefusesVolume(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", vercelYAML("alpha", "volumes:", "  - /data"))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-003", "volumes", "not applicable to Vercel") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR003VercelRefusesDatabase proves R-003 (S-5): a database on Vercel is
// refused as not applicable to Vercel.
func TestR003VercelRefusesDatabase(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", vercelYAML("alpha", "database: true"))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-003", "database", "not applicable to Vercel") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR003VercelFalseAndEmptyAreAccepted proves R-003 (S-5): always_on false,
// database false and an empty volumes list are not requests, so they pass.
func TestR003VercelFalseAndEmptyAreAccepted(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", vercelYAML("alpha", "always_on: false", "database: false", "volumes: []"))
	res := check(t, root, Options{})
	if len(res.Problems) != 0 {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR003VercelBudgetIsAcceptedAndIgnored proves R-003 (S-5): a memory
// budget on Vercel is accepted, and it does not count in the R-035 sum.
func TestR003VercelBudgetIsAcceptedAndIgnored(t *testing.T) {
	root := t.TempDir()
	write(t, root, "web/platform.yaml", vercelYAML("web", "memory_budget_mb: 4096"))
	write(t, root, "api/platform.yaml", railwayYAML("api", 512))
	res := check(t, root, Options{})
	if len(res.Problems) != 0 {
		t.Fatalf("Vercel budget was counted or refused: %v", lines(res.Problems))
	}
}

// TestR003VercelTwoProblemsAreBothReported proves R-003 (S-5): a Vercel
// description that asks for several things reports each.
func TestR003VercelTwoProblemsAreBothReported(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", vercelYAML("alpha", "always_on: true", "database: true"))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-003", "always_on") || !hasProblem(res.Problems, "R-003", "database") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR027RailwayDatabaseIsRefused proves R-027: a database on Railway is
// refused and the message names the rule.
func TestR027RailwayDatabaseIsRefused(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 8, "database: true"))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-027", "database", "nothing stateful on Railway") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR027RailwayVolumeIsRefused proves R-027: a stored volume on Railway is
// refused and the message names the rule.
func TestR027RailwayVolumeIsRefused(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 8, "volumes:", "  - /data"))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-027", "volumes", "nothing stateful on Railway") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR027RailwayNoStateIsAccepted proves R-027: database false and an empty
// volumes list do not ask for state.
func TestR027RailwayNoStateIsAccepted(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 8, "database: false", "volumes: []"))
	res := check(t, root, Options{})
	if len(res.Problems) != 0 {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR028MissingMemoryBudgetIsRefused proves R-028: a Railway description
// with no memory budget is refused and the message says the budget is missing.
func TestR028MissingMemoryBudgetIsRefused(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 0))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-028", "memory_budget_mb", "missing") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR028ZeroBudgetIsASchemaProblem proves R-028: a budget of 0 is not a
// budget; the schema (minimum 1) refuses it naming the field.
func TestR028ZeroBudgetIsASchemaProblem(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 0, "memory_budget_mb: 0"))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-001", "memory_budget_mb") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR050AlwaysOnRailwayIsRefused proves R-050: an always-on Railway service
// is refused and the message names the rule.
func TestR050AlwaysOnRailwayIsRefused(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 8, "always_on: true"))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-050", "always_on", "no always-on service on Railway") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR050AlwaysOnFalseIsAccepted proves R-050: always_on false is not a
// request for an always-on service.
func TestR050AlwaysOnFalseIsAccepted(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 8, "always_on: false"))
	res := check(t, root, Options{})
	if len(res.Problems) != 0 {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR050TwoRailwayProblemsInOneFileAreBothReported proves R-050 and R-027:
// one file that breaks two rules gets both lines.
func TestR050TwoRailwayProblemsInOneFileAreBothReported(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 0, "always_on: true", "database: true"))
	res := check(t, root, Options{})
	for _, rule := range []string{"R-050", "R-027", "R-028"} {
		if !hasProblem(res.Problems, rule) {
			t.Errorf("missing %s in %v", rule, lines(res.Problems))
		}
	}
}

// TestR035SumAbove512IsRefused proves R-035: budgets that add up to more than
// 512 MB fail, and the message shows the sum and each service's budget.
func TestR035SumAbove512IsRefused(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 300))
	write(t, root, "beta/platform.yaml", railwayYAML("beta", 213))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-035", "513", "alpha", "300", "beta", "213") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR035SumExactly512Passes proves R-035: the ceiling is inclusive.
func TestR035SumExactly512Passes(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 300))
	write(t, root, "beta/platform.yaml", railwayYAML("beta", 212))
	res := check(t, root, Options{})
	if len(res.Problems) != 0 {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR035SingleBudgetAbove512IsRefused proves R-035: one service alone can
// break the ceiling.
func TestR035SingleBudgetAbove512IsRefused(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 513))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-035", "513") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR035VercelBudgetIsNotCounted proves R-035: only Railway budgets count.
func TestR035VercelBudgetIsNotCounted(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 500))
	write(t, root, "web/platform.yaml", vercelYAML("web", "memory_budget_mb: 100"))
	res := check(t, root, Options{})
	if len(res.Problems) != 0 {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR035SumCoversEveryDescriptionEvenWhenFiltered proves R-035: naming one
// project does not shrink the sum to that project.
func TestR035SumCoversEveryDescriptionEvenWhenFiltered(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 300))
	write(t, root, "beta/platform.yaml", railwayYAML("beta", 300))
	write(t, root, "web/platform.yaml", vercelYAML("web"))
	res := check(t, root, Options{Projects: []string{"alpha"}})
	if !hasProblem(res.Problems, "R-035", "600", "alpha", "beta") {
		t.Fatalf("got %v", lines(res.Problems))
	}
	// A Vercel project is not affected by the Railway sum.
	res = check(t, root, Options{Projects: []string{"web"}})
	if len(res.Problems) != 0 {
		t.Fatalf("Vercel project was blamed for the Railway sum: %v", lines(res.Problems))
	}
}

// TestR035FileCountsOnceAndAddsToSum proves R-035: a Railway description given
// with --file adds to the sum, and the same file found by discovery as well as
// --file is counted once.
func TestR035FileCountsOnceAndAddsToSum(t *testing.T) {
	root := t.TempDir()
	alpha := write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 300))
	res := check(t, root, Options{Files: []string{alpha}})
	if len(res.Problems) != 0 {
		t.Fatalf("double counted: %v", lines(res.Problems))
	}
	extra := write(t, root, "other/x.yaml", railwayYAML("other", 300))
	res = check(t, root, Options{Files: []string{extra}})
	if !hasProblem(res.Problems, "R-035", "600") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR035BrokenDescriptionDoesNotHideTheSum proves R-035: a description that
// fails another rule still has its budget counted when it can be read.
func TestR035BrokenDescriptionStillCounts(t *testing.T) {
	root := t.TempDir()
	write(t, root, "alpha/platform.yaml", railwayYAML("alpha", 400, "always_on: true"))
	write(t, root, "beta/platform.yaml", railwayYAML("beta", 200))
	res := check(t, root, Options{})
	if !hasProblem(res.Problems, "R-050") || !hasProblem(res.Problems, "R-035", "600") {
		t.Fatalf("got %v", lines(res.Problems))
	}
}

// TestR001ExamplesBehaveAsTheirCommentSays proves R-001, R-003, R-027, R-028
// and R-050 against the contract's own examples: each file is accepted or
// refused by the stage (schema or tool) that its leading comment names.
func TestR001ExamplesBehaveAsTheirCommentSays(t *testing.T) {
	s := loadSchema(t)
	entries, err := os.ReadDir(examplesDir)
	if err != nil {
		t.Fatal(err)
	}
	seen := 0
	for _, e := range entries {
		if !strings.HasSuffix(e.Name(), ".yaml") {
			continue
		}
		seen++
		path := filepath.Join(examplesDir, e.Name())
		raw, err := os.ReadFile(path)
		if err != nil {
			t.Fatal(err)
		}
		expected := expectedComment(string(raw))
		t.Run(e.Name(), func(t *testing.T) {
			d, schemaProblems := s.Parse(path, raw)
			var toolProblems []Problem
			if d != nil {
				toolProblems = CheckRules(path, d)
			}
			switch {
			case strings.Contains(expected, "accepted by the SCHEMA and by the TOOL"):
				if len(schemaProblems)+len(toolProblems) != 0 {
					t.Errorf("want accepted, got %v %v", schemaProblems, toolProblems)
				}
			case strings.Contains(expected, "rejected by the SCHEMA"):
				if len(schemaProblems) == 0 {
					t.Errorf("want the schema to reject it")
				}
			case strings.Contains(expected, "accepted by the SCHEMA; rejected by the TOOL"):
				if len(schemaProblems) != 0 {
					t.Errorf("schema should accept: %v", schemaProblems)
				}
				if len(toolProblems) == 0 {
					t.Errorf("want the tool to reject it")
				}
			default:
				t.Fatalf("cannot read the expectation from %q", expected)
			}
			// The whole path, as the command runs it, must agree.
			root := t.TempDir()
			res := check(t, root, Options{Files: []string{path}})
			wantProblems := !strings.Contains(expected, "accepted by the SCHEMA and by the TOOL")
			if wantProblems != (len(res.Problems) > 0) {
				t.Errorf("Check disagrees: %v", lines(res.Problems))
			}
		})
	}
	if seen == 0 {
		t.Fatal("no examples found")
	}
}

// expectedComment returns the "Expected:" paragraph of the leading comment as
// one line.
func expectedComment(src string) string {
	var b strings.Builder
	in := false
	for _, line := range strings.Split(src, "\n") {
		if !strings.HasPrefix(line, "#") {
			break
		}
		text := strings.TrimSpace(strings.TrimPrefix(line, "#"))
		if strings.HasPrefix(text, "Expected:") {
			in = true
		} else if strings.HasPrefix(text, "Illustrates:") || strings.HasPrefix(text, "Shows:") {
			in = false
		}
		if in {
			b.WriteString(text + " ")
		}
	}
	return b.String()
}

// TestR001ProblemLineFormat proves R-001: a problem is printed as
// "<path>: <message> (<R-NNN>)".
func TestR001ProblemLineFormat(t *testing.T) {
	p := Problem{Path: "a/platform.yaml", Message: "boom", Rule: "R-001"}
	if got, want := p.String(), "a/platform.yaml: boom (R-001)"; got != want {
		t.Errorf("got %q want %q", got, want)
	}
}

// TestR001FindRootWalksUpToGit proves R-001's discovery: the root is the
// nearest folder above the working directory that holds .git.
func TestR001FindRootWalksUpToGit(t *testing.T) {
	root := t.TempDir()
	write(t, root, ".git", "gitdir: elsewhere\n") // a file, as in a worktree
	deep := filepath.Join(root, "a", "b")
	if err := os.MkdirAll(deep, 0o755); err != nil {
		t.Fatal(err)
	}
	got, err := FindRoot(deep)
	if err != nil || got != root {
		t.Fatalf("got %q, %v; want %q", got, err, root)
	}
	if _, err := FindRoot(t.TempDir()); err == nil {
		t.Error("want an error when no .git is above")
	}
}
