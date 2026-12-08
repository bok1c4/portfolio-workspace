package gateworkflow

import (
	"encoding/base64"
	"os"
	"os/exec"
	"slices"
	"strings"
	"testing"

	"gopkg.in/yaml.v3"
)

const releasePath = "../../../.github/workflows/release.yml"

// releaseEnv is what the keyed step of a release is given (ADR-0010,
// decision 4): production's library variables, telemetry, and the writer
// address of the project named; never the serving address.
func checkReleaseStep(t *testing.T, where string, s step, project string) {
	t.Helper()
	want := map[string]string{
		"PROJECT":                  project,
		"PLATFORM_ENVIRONMENT":     "production",
		"CLOUDFLARE_GATEWAY_TOKEN": "${{ secrets.CLOUDFLARE_GATEWAY_TOKEN }}",
		"COUNT_STORE_SECRET":       "${{ secrets.COUNT_STORE_SECRET }}",
		"GRAFANA_OTLP_TOKEN":       "${{ secrets.GRAFANA_OTLP_TOKEN }}",
		"DATABASE_WRITER_URL":      "${{ " + strings.TrimSuffix(strings.TrimPrefix(project, "${{ "), " }}") + " == 'ask-boris' && secrets.ASK_BORIS_DATABASE_WRITER_URL_PROD || '' }}",
	}
	settings := map[string]bool{"PLATFORM_GATEWAY_URL": true, "PLATFORM_COUNT_STORE_URL": true,
		"OTEL_EXPORTER_OTLP_ENDPOINT": true, "OTEL_EXPORTER_OTLP_PROTOCOL": true, "GRAFANA_INSTANCE_ID": true}
	for k, v := range want {
		if s.Env[k] != v {
			t.Errorf("%s: keyed step env %s = %q, want %q", where, k, s.Env[k], v)
		}
	}
	for k, v := range s.Env {
		if _, known := want[k]; !known && !settings[k] {
			t.Errorf("%s: keyed step has an env %s the test does not know", where, k)
		}
		if strings.Contains(v, "toJSON(secrets)") || strings.Contains(v, "secrets[") {
			t.Errorf("%s: env %s takes secrets wholesale or by a computed name: %q", where, k, v)
		}
		if strings.Contains(v, "_DEV") {
			t.Errorf("%s: env %s names a development secret in a production release: %q", where, k, v)
		}
	}
	if _, ok := s.Env["DATABASE_URL"]; ok {
		t.Errorf("%s: the release is given the serving address; only the service holds it (C011-8)", where)
	}
	if !strings.HasSuffix(s.Env["PLATFORM_GATEWAY_URL"], "/portfolio-prod") ||
		s.Env["PLATFORM_COUNT_STORE_URL"] != "https://counts-prod.bok1c4.workers.dev" {
		t.Errorf("%s: the keyed step does not point at the production gateway and count store", where)
	}
	if s.Run != `bash platform/scripts/release-step.sh "$PROJECT"` {
		t.Errorf("%s: the keyed step runs %q", where, s.Run)
	}
}

// keyedSteps returns the indexes of the steps that read a secret, and fails
// on a secret passed to an action or an expression inside a run text.
func keyedSteps(t *testing.T, where string, steps []step) []int {
	t.Helper()
	var out []int
	for i, s := range steps {
		if strings.Contains(s.Run, "${{") {
			t.Errorf("%s: step %q: a run text holds an expression", where, s.Name)
		}
		if strings.HasPrefix(s.Uses, "actions/checkout@") && s.With["persist-credentials"] != false {
			t.Errorf("%s: checkout without persist-credentials: false", where)
		}
		for _, v := range s.With {
			if text, ok := v.(string); ok && strings.Contains(text, "secrets.") {
				t.Errorf("%s: step %q passes a secret to an action", where, s.Name+s.Uses)
			}
		}
		for _, v := range s.Env {
			if strings.Contains(v, "secrets.") {
				out = append(out, i)
				break
			}
		}
	}
	return out
}

// TestR083ReleaseJobRunsAfterTheEvalRunWithProductionKeys proves R-083 and
// ADR-0010 (decisions 3 and 4) for the gate's `release` job: a push to main
// only, behind PLATFORM_DEPLOY_ENABLED, after the key check, the eval run,
// its publication and the count stores; one release of a project at a time,
// never cancelled to make room; the install before any key; and one step,
// the last, that holds the production keys and the writer address alone.
func TestR083ReleaseJobRunsAfterTheEvalRunWithProductionKeys(t *testing.T) {
	w := load(t)
	j := w.Jobs["release"]
	if j == nil {
		t.Fatal("job release is missing")
	}
	for _, want := range []string{
		"!cancelled()", pushToMain, "vars.PLATFORM_DEPLOY_ENABLED == 'true'",
		"needs.keys.result == 'success'",
		"needs.evals.result == 'success'",
		"needs.publish.result == 'success'",
		"(needs.cloudflare-dev.result == 'success' || needs.cloudflare-dev.result == 'skipped')",
		"(needs.cloudflare-prod.result == 'success' || needs.cloudflare-prod.result == 'skipped')",
		"needs.changed.outputs.release_projects != '[]'",
	} {
		if !strings.Contains(j.If, want) {
			t.Errorf("release if lacks %q: %q", want, j.If)
		}
	}
	if strings.Contains(j.If, "needs.evals.result == 'skipped'") {
		t.Errorf("release runs after a skipped eval run: %q", j.If)
	}
	for _, n := range []string{"changed", "secrets", "checks", "tests", "keys", "judge", "publish-judge", "evals", "publish", "cloudflare-dev", "cloudflare-prod"} {
		if !slices.Contains(needs(j), n) {
			t.Errorf("release does not need %s", n)
		}
	}
	if j.Environment != "production" || len(j.Env) > 0 || j.Permissions != nil {
		t.Errorf("environment %v, job env %v, permissions %v: want production, no job env, the workflow's read-only token", j.Environment, j.Env, j.Permissions)
	}
	if j.Concurrency["group"] != "release-prod-${{ matrix.project }}" || j.Concurrency["cancel-in-progress"] != false {
		t.Errorf("concurrency = %v", j.Concurrency)
	}
	if !strings.Contains(j.raw, "fromJSON(needs.changed.outputs.release_projects)") {
		t.Error("the release matrix does not take release_projects")
	}
	keyed := keyedSteps(t, "release", j.Steps)
	if len(keyed) != 1 || keyed[0] != len(j.Steps)-1 {
		t.Fatalf("steps reading secrets: %v of %d; want the last one only", keyed, len(j.Steps))
	}
	installed := slices.IndexFunc(j.Steps, func(s step) bool { return strings.Contains(s.Run, "sh evals/bin/install.sh \"$PROJECT\"") })
	if installed < 0 || installed > keyed[0] {
		t.Errorf("the install (%d) does not come before the keyed step (%d)", installed, keyed[0])
	}
	checkReleaseStep(t, "release", j.Steps[keyed[0]], "${{ matrix.project }}")
	if secretRefs(j.raw) != 4 {
		t.Errorf("the job names %d secrets, want 4", secretRefs(j.raw))
	}
}

// TestR083ChangedListsTheProjectsToRelease proves ADR-0010 (decision 2): the
// `changed` job gives `release_projects`, asked of each touched description
// by release-projects.sh (`run release --has-command`) with no key.
func TestR083ChangedListsTheProjectsToRelease(t *testing.T) {
	w := load(t)
	c := w.Jobs["changed"]
	if c == nil || !strings.Contains(c.raw, "release_projects: ${{ steps.list.outputs.release_projects }}") {
		t.Fatal("changed has no output release_projects")
	}
	if !strings.Contains(c.raw, `bash platform/scripts/release-projects.sh "$projects"`) || secretRefs(c.raw) != 0 {
		t.Error("changed does not ask each description, or reads a secret")
	}
}

// fakeReleaseAsker writes a platformctl whose `run release P --has-command`
// answers true for alpha, false for beta, fails for broken, and prints
// something else for odd.
func fakeReleaseAsker(t *testing.T) string {
	t.Helper()
	bin := t.TempDir()
	fake := `#!/bin/sh
case "$3" in
alpha) echo true ;;
beta) echo false ;;
odd) echo maybe ;;
*) echo "broken: description is missing (R-001)"; exit 1 ;;
esac
`
	if err := os.WriteFile(bin+"/platformctl", []byte(fake), 0o755); err != nil {
		t.Fatal(err)
	}
	return bin
}

// TestR083ReleaseListFailsClosed proves R-083's second criterion for the
// list `gate` checks (ADR-0010, decision 2): platform/scripts/
// release-projects.sh lists the projects that name a release command, and
// when any description cannot be asked, or answers anything but true or
// false, or the input is not an array of names, it prints nothing and
// fails. Found in review on 2026-12-08: the first version built the list in
// a pipeline, which under GitHub's `bash -e` (no pipefail) printed `[]` and
// passed when a description could not be asked.
func TestR083ReleaseListFailsClosed(t *testing.T) {
	bin := fakeReleaseAsker(t)
	for _, c := range []struct {
		in, out string
		ok      bool
	}{
		{`["alpha","beta"]`, `["alpha"]`, true},
		{`["beta"]`, `[]`, true},
		{`[]`, `[]`, true},
		{`["alpha","broken"]`, ``, false},
		{`["broken","alpha"]`, ``, false},
		{`["odd"]`, ``, false},
		{`not json`, ``, false},
		{`{"alpha":1}`, ``, false},
		{`[1]`, ``, false},
	} {
		cmd := exec.Command("bash", "../../scripts/release-projects.sh", c.in)
		cmd.Env = []string{"PATH=" + bin + ":" + os.Getenv("PATH")}
		var stdout strings.Builder
		cmd.Stdout = &stdout
		err := cmd.Run()
		if (err == nil) != c.ok || strings.TrimSpace(stdout.String()) != c.out {
			t.Errorf("%s: ok=%v, stdout %q; want ok=%v, stdout %q", c.in, err == nil, stdout.String(), c.ok, c.out)
		}
	}
}

// TestR083ChangedStepEndsWhenTheListFails proves the same through the
// `changed` step's own line, run as GitHub runs a step with no shell named
// (`bash -e`, no pipefail): when the list cannot be built, the step ends
// there and never writes release_projects.
func TestR083ChangedStepEndsWhenTheListFails(t *testing.T) {
	w := load(t)
	const line = `release_projects=$(bash platform/scripts/release-projects.sh "$projects")`
	var run string
	for _, s := range w.Jobs["changed"].Steps {
		if strings.Contains(s.Run, "release_projects=") {
			run = s.Run
		}
	}
	if !strings.Contains(run, line+"\n") {
		t.Fatalf("the changed step does not build the list with %q", line)
	}
	for _, l := range strings.Split(run, "\n") {
		if strings.Contains(l, "release_projects=$(") && strings.TrimSpace(l) != line {
			t.Errorf("the list is built some other way too: %q", l)
		}
	}
	bin := fakeReleaseAsker(t)
	for _, c := range []struct {
		projects string
		ok       bool
	}{{`["alpha","beta"]`, true}, {`["alpha","broken"]`, false}} {
		cmd := exec.Command("bash", "-e", "-c", line+`; echo "release_projects=$release_projects"`)
		cmd.Dir = "../../.."
		cmd.Env = []string{"PATH=" + bin + ":" + os.Getenv("PATH"), "projects=" + c.projects}
		out, err := cmd.CombinedOutput()
		wrote := strings.Contains(string(out), "release_projects=")
		if (err == nil) != c.ok || wrote != c.ok {
			t.Errorf("%s: ok=%v, wrote=%v, want %v\n%s", c.projects, err == nil, wrote, c.ok, out)
		}
	}
}

// gateReleaseCheck returns the gate's step that checks the release.
func gateReleaseCheck(t *testing.T, w workflow) step {
	t.Helper()
	g := w.Jobs["gate"]
	for _, s := range g.Steps {
		if strings.Contains(s.Env["RELEASE"], "needs.release.result") {
			return s
		}
	}
	t.Fatal("gate has no step that reads needs.release.result")
	return step{}
}

// TestR083GateFailsWithoutARelease proves R-083's second criterion and
// ADR-0010 (decision 5): on a push to main, `gate` fails when a touched
// project names a release command and `release` did not succeed, skipped
// and cancelled included; it passes when nothing needs a release, when the
// release succeeded, and on a pull request; `gate` and `deploy` need it.
func TestR083GateFailsWithoutARelease(t *testing.T) {
	w := load(t)
	for _, name := range []string{"gate", "deploy"} {
		if !slices.Contains(needs(w.Jobs[name]), "release") {
			t.Errorf("%s does not need release", name)
		}
	}
	s := gateReleaseCheck(t, w)
	if s.Env["RELEASE_PROJECTS"] != "${{ needs.changed.outputs.release_projects }}" ||
		s.Env["EVENT"] != "${{ github.event_name }}" || s.Env["REF"] != "${{ github.ref }}" {
		t.Fatalf("the check's env is %v", s.Env)
	}
	for _, c := range []struct {
		event, ref, projects, release string
		pass                          bool
	}{
		{"push", "refs/heads/main", `["ask-boris"]`, "success", true},
		{"push", "refs/heads/main", `["ask-boris"]`, "skipped", false},
		{"push", "refs/heads/main", `["ask-boris"]`, "failure", false},
		{"push", "refs/heads/main", `["ask-boris"]`, "cancelled", false},
		{"push", "refs/heads/main", `["ask-boris"]`, "", false},
		{"push", "refs/heads/main", `[]`, "skipped", true},
		{"pull_request", "refs/pull/1/merge", `["ask-boris"]`, "skipped", true},
	} {
		cmd := exec.Command("bash", "-eo", "pipefail", "-c", s.Run)
		cmd.Env = []string{"PATH=" + os.Getenv("PATH"), "EVENT=" + c.event, "REF=" + c.ref,
			"RELEASE_PROJECTS=" + c.projects, "RELEASE=" + c.release}
		out, err := cmd.CombinedOutput()
		if (err == nil) != c.pass {
			t.Errorf("%s %s release=%q: pass=%v, want %v\n%s", c.event, c.projects, c.release, err == nil, c.pass, out)
		}
	}
}

// TestR083HandStartKeepsTheGateRules proves ADR-0010 (decision 6) for
// release.yml: started by hand only, from main only, in production, in the
// gate's concurrency group; it asks that the project names a release
// command and that the commit's gate passed before any key is read; the
// input reaches the shell through env only; one step, the last, holds the
// keys, as in the gate's job.
func TestR083HandStartKeepsTheGateRules(t *testing.T) {
	raw, err := os.ReadFile(releasePath)
	if err != nil {
		t.Fatal(err)
	}
	var w workflow
	if err := yaml.Unmarshal(raw, &w); err != nil {
		t.Fatal(err)
	}
	if len(w.On) != 1 || w.On["workflow_dispatch"] == nil {
		t.Fatalf("triggers = %v, want workflow_dispatch only", w.On)
	}
	if len(w.Permissions) != 1 || w.Permissions["contents"] != "read" {
		t.Fatalf("workflow permissions = %v", w.Permissions)
	}
	if len(w.Jobs) != 1 || w.Jobs["release"] == nil {
		t.Fatalf("jobs = %v, want release only", w.Jobs)
	}
	j := w.Jobs["release"]
	if j.If != "github.ref == 'refs/heads/main'" || j.Environment != "production" {
		t.Errorf("if %q, environment %v", j.If, j.Environment)
	}
	if p, ok := j.Permissions.(map[string]any); !ok || len(p) != 2 || p["contents"] != "read" || p["checks"] != "read" {
		t.Errorf("permissions %v: want contents and checks read only", j.Permissions)
	}
	if j.Concurrency["group"] != "release-prod-${{ inputs.project }}" || j.Concurrency["cancel-in-progress"] != false {
		t.Errorf("concurrency = %v", j.Concurrency)
	}
	keyed := keyedSteps(t, "release.yml", j.Steps)
	if len(keyed) != 1 || keyed[0] != len(j.Steps)-1 {
		t.Fatalf("steps reading secrets: %v of %d; want the last one only", keyed, len(j.Steps))
	}
	asked := slices.IndexFunc(j.Steps, func(s step) bool { return strings.Contains(s.Run, `platformctl run release "$PROJECT" --has-command`) })
	gated := slices.IndexFunc(j.Steps, func(s step) bool { return strings.Contains(s.Run, "check-runs?check_name=gate") })
	installed := slices.IndexFunc(j.Steps, func(s step) bool { return strings.Contains(s.Run, `sh evals/bin/install.sh "$PROJECT"`) })
	if asked < 0 || gated < 0 || installed < 0 || !(asked < installed && gated < installed && installed < keyed[0]) {
		t.Errorf("want the two questions (%d, %d), then the install (%d), then the keyed step (%d)", asked, gated, installed, keyed[0])
	}
	checkReleaseStep(t, "release.yml", j.Steps[keyed[0]], "${{ inputs.project }}")
	if secretRefs(string(raw)) != 4 {
		t.Errorf("the workflow names %d secrets, want 4", secretRefs(string(raw)))
	}
}

// TestR083ReleaseStepBuildsTheHeaderAndDropsTheToken proves C-002 and R-042
// for platform/scripts/release-step.sh, as for eval-step.sh: the header is
// built and masked before it is used, the raw token is not in the release
// command's environment, and the command run is `run release`.
func TestR083ReleaseStepBuildsTheHeaderAndDropsTheToken(t *testing.T) {
	bin := t.TempDir()
	fake := "#!/bin/sh\necho \"args=$*\"\necho \"headers=$OTEL_EXPORTER_OTLP_HEADERS\"\necho \"endpoint=$OTEL_EXPORTER_OTLP_ENDPOINT\"\necho \"token=${GRAFANA_OTLP_TOKEN:-unset}\"\n"
	if err := os.WriteFile(bin+"/platformctl", []byte(fake), 0o755); err != nil {
		t.Fatal(err)
	}
	run := func(env ...string) string {
		cmd := exec.Command("bash", "../../scripts/release-step.sh", "ask-boris")
		cmd.Env = append([]string{"PATH=" + bin + ":" + os.Getenv("PATH"), "OTEL_EXPORTER_OTLP_ENDPOINT=https://otlp.example/otlp"}, env...)
		out, err := cmd.CombinedOutput()
		if err != nil {
			t.Fatalf("%v: %s", err, out)
		}
		return string(out)
	}
	out := run("GRAFANA_OTLP_TOKEN=glc_test-token", "GRAFANA_INSTANCE_ID=1950583")
	basic := base64.StdEncoding.EncodeToString([]byte("1950583:glc_test-token"))
	for _, want := range []string{"::add-mask::" + basic, "args=run release ask-boris",
		"headers=Authorization=Basic%20" + basic, "endpoint=https://otlp.example/otlp", "token=unset"} {
		if !strings.Contains(out, want) {
			t.Errorf("output lacks %q:\n%s", want, out)
		}
	}
	if strings.Index(out, "::add-mask::") > strings.Index(out, "headers=") {
		t.Error("the header was printed before it was masked")
	}
	out = run("GRAFANA_INSTANCE_ID=1950583")
	if !strings.Contains(out, "headers=\n") || !strings.Contains(out, "sends no telemetry") || !strings.Contains(out, "args=run release ask-boris") {
		t.Errorf("without a token no header, and the release still runs:\n%s", out)
	}
}

// git runs git in dir with a fixed identity and returns its trimmed output.
func gitAt(t *testing.T, dir string, args ...string) string {
	t.Helper()
	full := append([]string{"-c", "user.name=t", "-c", "user.email=t@example.invalid",
		"-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main"}, args...)
	cmd := exec.Command("git", full...)
	cmd.Dir = dir
	out, err := cmd.CombinedOutput()
	if err != nil {
		t.Fatalf("git %v: %v\n%s", args, err, out)
	}
	return strings.TrimSpace(string(out))
}

// TestR083NewestReleaseWins proves ADR-0010's decision 9 for
// platform/scripts/release-newest.sh: a release goes on when its commit is
// main's head or main moved on without touching its project, and is refused
// when a newer commit on main touches the project, when its commit is not
// in main's history, and when main cannot be fetched or compared.
func TestR083NewestReleaseWins(t *testing.T) {
	origin := t.TempDir()
	gitAt(t, origin, "init", "-q", "--bare")
	work := t.TempDir()
	gitAt(t, work, "init", "-q")
	gitAt(t, work, "remote", "add", "origin", origin)
	commit := func(name string) string {
		if err := os.WriteFile(work+"/"+name, []byte(name), 0o644); err != nil {
			t.Fatal(err)
		}
		gitAt(t, work, "add", "-A")
		gitAt(t, work, "commit", "-q", "-m", name)
		return gitAt(t, work, "rev-parse", "HEAD")
	}
	older := commit("a")
	head := commit("b")
	gitAt(t, work, "push", "-q", "origin", "HEAD:refs/heads/main")
	gitAt(t, work, "checkout", "-q", "-b", "side", older)
	side := commit("c")

	bin := t.TempDir()
	// A platformctl whose `changed` prints FAKE_CHANGED, or fails when it
	// is `fail`.
	fake := "#!/bin/sh\n[ \"$1\" = changed ] || exit 9\n[ \"$FAKE_CHANGED\" = fail ] && { echo broken >&2; exit 1; }\necho \"$FAKE_CHANGED\"\n"
	if err := os.WriteFile(bin+"/platformctl", []byte(fake), 0o755); err != nil {
		t.Fatal(err)
	}
	script, err := os.Getwd()
	if err != nil {
		t.Fatal(err)
	}
	script += "/../../scripts/release-newest.sh"
	for _, c := range []struct {
		name, dir, sha, changed, want string
		ok                            bool
	}{
		{"the head", work, head, `["alpha"]`, "is main's head", true},
		{"main moved on elsewhere", work, older, `["beta"]`, "this release is the newest", true},
		{"main moved on, nothing touched", work, older, `[]`, "this release is the newest", true},
		{"superseded", work, older, `["alpha","beta"]`, "supersedes this one", false},
		{"not in main's history", work, side, `[]`, "not in main's history", false},
		{"cannot compare", work, older, "fail", "cannot compare", false},
		{"not an array", work, older, `{"alpha":1}`, "cannot read the projects", false},
		{"no main to fetch", t.TempDir(), head, `[]`, "cannot fetch main", false},
	} {
		if c.name == "no main to fetch" {
			gitAt(t, c.dir, "init", "-q")
		}
		cmd := exec.Command("bash", script, "alpha")
		cmd.Dir = c.dir
		cmd.Env = []string{"PATH=" + bin + ":" + os.Getenv("PATH"), "GITHUB_SHA=" + c.sha, "FAKE_CHANGED=" + c.changed,
			"HOME=" + t.TempDir(), "GIT_TERMINAL_PROMPT=0"}
		out, err := cmd.CombinedOutput()
		if (err == nil) != c.ok || !strings.Contains(string(out), c.want) {
			t.Errorf("%s: ok=%v, want %v and %q\n%s", c.name, err == nil, c.ok, c.want, out)
		}
	}
}

// TestR083BothReleasesAskWhetherTheyAreNewest proves ADR-0010's decision 9
// in the workflows: the gate's `release` job and release.yml check out the
// whole history and run release-newest.sh, with no secret, as the step just
// before the keyed one.
func TestR083BothReleasesAskWhetherTheyAreNewest(t *testing.T) {
	gate := load(t).Jobs["release"]
	raw, err := os.ReadFile(releasePath)
	if err != nil {
		t.Fatal(err)
	}
	var hand workflow
	if err := yaml.Unmarshal(raw, &hand); err != nil {
		t.Fatal(err)
	}
	for name, j := range map[string]*job{"gate.yml release": gate, "release.yml release": hand.Jobs["release"]} {
		if j == nil {
			t.Fatalf("%s is missing", name)
		}
		checkout := slices.IndexFunc(j.Steps, func(s step) bool { return strings.HasPrefix(s.Uses, "actions/checkout@") })
		if checkout < 0 || j.Steps[checkout].With["fetch-depth"] != 0 {
			t.Errorf("%s: the checkout does not fetch the whole history", name)
		}
		keyed := keyedSteps(t, name, j.Steps)
		if len(keyed) != 1 || keyed[0] < 1 {
			t.Fatalf("%s: steps reading secrets: %v", name, keyed)
		}
		s := j.Steps[keyed[0]-1]
		if s.Run != `bash platform/scripts/release-newest.sh "$PROJECT"` || len(s.Env) != 1 {
			t.Errorf("%s: the step before the keyed one is %q with env %v", name, s.Run, s.Env)
		}
	}
}
