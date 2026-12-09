package gateworkflow

import (
	"encoding/base64"
	"os"
	"os/exec"
	"regexp"
	"slices"
	"strings"
	"testing"

	"gopkg.in/yaml.v3"
)

const gatePath = "../../../.github/workflows/gate.yml"

const pushToMain = "github.event_name == 'push' && github.ref == 'refs/heads/main'"

type step struct {
	Name             string            `yaml:"name"`
	ID               string            `yaml:"id"`
	If               string            `yaml:"if"`
	Uses             string            `yaml:"uses"`
	Run              string            `yaml:"run"`
	With             map[string]any    `yaml:"with"`
	Env              map[string]string `yaml:"env"`
	WorkingDirectory string            `yaml:"working-directory"`
	TimeoutMinutes   int               `yaml:"timeout-minutes"`
}

type job struct {
	Needs          any               `yaml:"needs"`
	If             string            `yaml:"if"`
	Environment    any               `yaml:"environment"`
	Permissions    any               `yaml:"permissions"`
	TimeoutMinutes int               `yaml:"timeout-minutes"`
	Concurrency    map[string]any    `yaml:"concurrency"`
	Env            map[string]string `yaml:"env"`
	Steps          []step            `yaml:"steps"`
	raw            string
}

type workflow struct {
	On          map[string]any `yaml:"on"`
	Permissions map[string]any `yaml:"permissions"`
	Jobs        map[string]*job
}

func load(t *testing.T) workflow {
	t.Helper()
	raw, err := os.ReadFile(gatePath)
	if err != nil {
		t.Fatal(err)
	}
	var w workflow
	if err := yaml.Unmarshal(raw, &w); err != nil {
		t.Fatal(err)
	}
	// Each job's own text, to search for `secrets.` anywhere in it.
	var tree struct {
		Jobs map[string]yaml.Node `yaml:"jobs"`
	}
	if err := yaml.Unmarshal(raw, &tree); err != nil {
		t.Fatal(err)
	}
	for name, node := range tree.Jobs {
		out, err := yaml.Marshal(&node)
		if err != nil {
			t.Fatal(err)
		}
		w.Jobs[name].raw = string(out)
	}
	return w
}

func needs(j *job) []string {
	switch v := j.Needs.(type) {
	case string:
		return []string{v}
	case []any:
		var out []string
		for _, n := range v {
			out = append(out, n.(string))
		}
		return out
	}
	return nil
}

// TestR040TriggersArePullRequestAndPushOnly proves R-040 (rule 1 of the
// header): no trigger that runs a fork's code with secrets.
func TestR040TriggersArePullRequestAndPushOnly(t *testing.T) {
	w := load(t)
	var got []string
	for k := range w.On {
		got = append(got, k)
	}
	slices.Sort(got)
	if !slices.Equal(got, []string{"pull_request", "push"}) {
		t.Fatalf("triggers = %v, want pull_request and push only", got)
	}
	if len(w.Permissions) != 1 || w.Permissions["contents"] != "read" {
		t.Fatalf("workflow permissions = %v, want contents: read only", w.Permissions)
	}
	// ADR-0007 and ADR-0008: four jobs set their own permissions, and only
	// these.
	allowed := map[string]map[string]string{
		"evals":         {"contents": "read", "actions": "read"},
		"publish":       {"contents": "write", "actions": "read"},
		"judge":         {"contents": "read", "actions": "read"},
		"publish-judge": {"contents": "write", "actions": "read"},
	}
	for name, j := range w.Jobs {
		if j.Permissions == nil {
			continue
		}
		want, ok := allowed[name]
		got, isMap := j.Permissions.(map[string]any)
		if !ok || !isMap || len(got) != len(want) {
			t.Errorf("job %s sets permissions %v; only the eval, judge and publish jobs may, as ADR-0007 and ADR-0008 say", name, j.Permissions)
			continue
		}
		for k, v := range want {
			if got[k] != v {
				t.Errorf("job %s: permission %s = %v, want %s", name, k, got[k], v)
			}
		}
	}
}

// TestR040PublishJobHoldsOnlyTheTokenWhereADR0007Says proves ADR-0007's
// limits on the one job that may write: push to main only; no environment
// and no secret; nothing of the project installed; the workflow's token on
// exactly two steps, one that reads this run's jobs through gh and one
// that runs the push script; and gate and deploy need it.
func TestR040PublishJobHoldsOnlyTheTokenWhereADR0007Says(t *testing.T) {
	checkPublishJob(t, "publish", "evals ($PROJECT)", "--kind eval --commit")
}

// TestR040JudgePublishJobHoldsOnlyTheTokenWhereADR0008Says proves the same
// for the judge measurement's publish job (ADR-0008, decision 4): the kind
// judge_agreement, who the run was read from the job `judge (evals)`.
func TestR040JudgePublishJobHoldsOnlyTheTokenWhereADR0008Says(t *testing.T) {
	checkPublishJob(t, "publish-judge", "judge (evals)", "--kind judge_agreement --commit")
}

func checkPublishJob(t *testing.T, name, evalJob, kind string) {
	t.Helper()
	w := load(t)
	j := w.Jobs[name]
	if j == nil {
		t.Fatalf("job %s is missing", name)
	}
	if !strings.Contains(j.raw, "select(.name == \\\""+evalJob+"\\\")") || !strings.Contains(j.raw, kind) {
		t.Errorf("%s does not read who the run was from %q or does not publish with %q", name, evalJob, kind)
	}
	if !strings.Contains(j.If, pushToMain) || !strings.Contains(j.If, "always()") {
		t.Errorf("if %q: want always() and a push to main", j.If)
	}
	if j.Environment != nil || strings.Contains(j.raw, "secrets.") {
		t.Error("publish names an environment or a secret")
	}
	if len(j.Env) > 0 {
		t.Errorf("job-level env %v", j.Env)
	}
	tokened := 0
	for _, s := range j.Steps {
		if strings.Contains(s.Run, "${{") {
			t.Errorf("step %q: a run text holds an expression", s.Name)
		}
		if strings.HasPrefix(s.Uses, "actions/checkout@") && s.With["persist-credentials"] != false {
			t.Errorf("step %q: a checkout keeps a credential", s.Name+s.Uses)
		}
		if strings.Contains(s.Run, "install.sh") && strings.Contains(s.Run, "PROJECT") {
			t.Errorf("the harness is installed with the project under evaluation: %q", s.Run)
		}
		has := false
		for _, v := range s.Env {
			if strings.Contains(v, "github.token") {
				has = true
			}
		}
		if !has {
			continue
		}
		tokened++
		switch {
		case strings.HasPrefix(s.Run, "job=$(gh api \"repos/$REPO/actions/runs/$RUN_ID/attempts/$ATTEMPT/jobs\""):
		case s.Run == "bash platform/scripts/push-eval-results.sh eval-results":
		default:
			t.Errorf("the token reaches a step that runs %q", s.Run)
		}
	}
	if tokened != 2 {
		t.Errorf("the token reaches %d steps, want 2", tokened)
	}
	for _, other := range []string{"deploy", "gate"} {
		if !slices.Contains(needs(w.Jobs[other]), name) {
			t.Errorf("%s does not need %s", other, name)
		}
	}
	raw, err := os.ReadFile("../../scripts/push-eval-results.sh")
	if err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(string(raw), "ref=refs/heads/eval-results") || strings.Count(string(raw), "git push") != 1 ||
		!strings.Contains(string(raw), `git push -q origin "HEAD:$ref"`) {
		t.Error("the push script must push HEAD to refs/heads/eval-results and nothing else")
	}
}

// TestR040NoKeyInAPullRequestJob proves R-040 and R-006 (rule 3): every job
// that names an environment or reads a secret is limited to a push to main
// by its own `if:`, and every other job reads none.
func TestR040NoKeyInAPullRequestJob(t *testing.T) {
	w := load(t)
	for name, j := range w.Jobs {
		readsKey := strings.Contains(j.raw, "secrets.") || j.Environment != nil
		if readsKey && !strings.Contains(j.If, pushToMain) {
			t.Errorf("job %s reads a secret or names an environment, but its if (%q) does not limit it to a push to main", name, j.If)
		}
	}
	for _, name := range []string{"changed", "secrets", "checks", "tests", "gate"} {
		j := w.Jobs[name]
		if j == nil {
			t.Fatalf("job %s is missing", name)
		}
		if strings.Contains(j.raw, "secrets.") || j.Environment != nil {
			t.Errorf("job %s runs on pull requests and must not read a secret or name an environment", name)
		}
	}
}

// TestR040ActionsArePinned proves R-040 (rule 4): every action is a local
// one or pinned to a full commit SHA.
func TestR040ActionsArePinned(t *testing.T) {
	w := load(t)
	pinned := regexp.MustCompile(`^[a-z0-9-]+/[a-z0-9-]+@[0-9a-f]{40}$`)
	for name, j := range w.Jobs {
		for _, s := range j.Steps {
			if s.Uses != "" && !strings.HasPrefix(s.Uses, "./") && !pinned.MatchString(s.Uses) {
				t.Errorf("job %s uses %q, not pinned to a commit", name, s.Uses)
			}
		}
	}
}

// TestR006CountStoreJobs proves R-006, R-004 and R-040 for the
// `cloudflare-*` jobs (design, "Deploy"): push to main only, each behind its
// own switch, its own environment, the checks before it, its two keys only
// on the step that runs the script, no key in any command text.
func TestR006CountStoreJobs(t *testing.T) {
	w := load(t)
	cases := []struct {
		job, env, own, other string
		needs                []string
	}{
		{"cloudflare-dev", "development", "PLATFORM_STORE_DEV_ENABLED", "PLATFORM_STORE_PROD_ENABLED",
			[]string{"changed", "secrets", "checks", "tests"}},
		{"cloudflare-prod", "production", "PLATFORM_STORE_PROD_ENABLED", "PLATFORM_STORE_DEV_ENABLED",
			[]string{"changed", "secrets", "checks", "tests", "keys", "evals", "cloudflare-dev"}},
	}
	for _, c := range cases {
		t.Run(c.job, func(t *testing.T) {
			j := w.Jobs[c.job]
			if j == nil {
				t.Fatalf("job %s is missing", c.job)
			}
			// cloudflare-prod hangs below `judge` (through `evals`), which is
			// skipped until `evals` names its command, so it names each need
			// instead of `success()` (see TestR006NoJobBelowTheJudgeUsesSuccess).
			start := "success()"
			if c.job == "cloudflare-prod" {
				start = "!cancelled()"
			}
			wants := []string{start, pushToMain, "vars." + c.own + " == 'true'", "needs.changed.outputs.store == 'true'"}
			if c.job == "cloudflare-prod" {
				for _, n := range c.needs {
					wants = append(wants, "needs."+n+".result == 'success'")
				}
			}
			for _, want := range wants {
				if !strings.Contains(j.If, want) {
					t.Errorf("if %q lacks %q", j.If, want)
				}
			}
			for _, bad := range []string{"always()", "failure()", "pull_request", c.other, "||", "skipped"} {
				if strings.Contains(j.If, bad) {
					t.Errorf("if %q contains %q", j.If, bad)
				}
			}
			if c.job == "cloudflare-dev" && strings.Contains(j.If, "cancelled()") {
				t.Errorf("if %q contains cancelled()", j.If)
			}
			for _, n := range c.needs {
				if !slices.Contains(needs(j), n) {
					t.Errorf("needs %v lacks %s", needs(j), n)
				}
			}
			if j.Environment != c.env {
				t.Errorf("environment = %v, want %s", j.Environment, c.env)
			}
			if j.TimeoutMinutes <= 0 || j.TimeoutMinutes > 30 {
				t.Errorf("timeout-minutes = %d", j.TimeoutMinutes)
			}
			if j.Concurrency["group"] != c.job || j.Concurrency["cancel-in-progress"] != false {
				t.Errorf("concurrency = %v, want group %s, cancel-in-progress false", j.Concurrency, c.job)
			}
			if len(j.Env) > 0 {
				t.Errorf("job-level env %v: keys go on the script's step only", j.Env)
			}
			withKeys := 0
			for _, s := range j.Steps {
				if strings.HasPrefix(s.Uses, "actions/checkout@") && s.With["persist-credentials"] != false {
					t.Errorf("checkout without persist-credentials: false")
				}
				if strings.HasPrefix(s.Uses, "actions/setup-node@") && s.With["node-version"] != "22" {
					t.Errorf("node-version = %v, want 22", s.With["node-version"])
				}
				if strings.Contains(s.Run, "${{") {
					t.Errorf("a run text holds an expression: %q", s.Run)
				}
				if strings.Contains(s.Run, "npm ci") && (len(s.Env) > 0 || s.WorkingDirectory != "platform/store/worker") {
					t.Errorf("npm ci must run in platform/store/worker with no env, got %v in %q", s.Env, s.WorkingDirectory)
				}
				if strings.Contains(s.Run, "npx") {
					t.Errorf("wrangler comes from the lock file, not npx: %q", s.Run)
				}
				if len(s.Env) == 0 {
					continue
				}
				withKeys++
				want := map[string]string{
					"CLOUDFLARE_EDIT_TOKEN": "${{ secrets.CLOUDFLARE_EDIT_TOKEN }}",
					"COUNT_STORE_SECRET":    "${{ secrets.COUNT_STORE_SECRET }}",
				}
				if len(s.Env) != len(want) {
					t.Errorf("step env %v, want exactly %v", s.Env, want)
				}
				for k, v := range want {
					if s.Env[k] != v {
						t.Errorf("step env %s = %q, want %q", k, s.Env[k], v)
					}
				}
				short := map[string]string{"development": "dev", "production": "prod"}[c.env]
				if s.Run != "bash platform/scripts/deploy-count-store.sh "+short {
					t.Errorf("the step with the keys runs %q", s.Run)
				}
			}
			if withKeys != 1 {
				t.Errorf("%d steps hold keys, want 1", withKeys)
			}
			// T-16: platformctl is built, with no secret, before the step
			// that runs the script, whose step 4 renders the limits and
			// the gateway route with it.
			setup, keyed := -1, -1
			for i, s := range j.Steps {
				if s.Uses == "./.github/actions/setup-platformctl" {
					setup = i
					if len(s.Env) > 0 || len(s.With) > 0 {
						t.Errorf("setup-platformctl is given %v %v", s.Env, s.With)
					}
				}
				if len(s.Env) > 0 {
					keyed = i
				}
			}
			if setup < 0 || setup > keyed {
				t.Errorf("setup-platformctl at step %d, the script at %d: want it before", setup, keyed)
			}
		})
	}
}

// TestR006NoJobBelowTheJudgeUsesSuccess guards against the fault seen on
// 2026-12-09 (gate run 48184285805): GitHub's `success()` is false when any
// job further up the chain was skipped, and `judge` is skipped until `evals`
// names its command (ADR-0008), so a job below it gated on `success()` is
// always skipped. Every such job names the results it needs instead.
func TestR006NoJobBelowTheJudgeUsesSuccess(t *testing.T) {
	w := load(t)
	var below func(name string, seen map[string]bool) bool
	below = func(name string, seen map[string]bool) bool {
		if seen[name] {
			return false
		}
		seen[name] = true
		for _, n := range needs(w.Jobs[name]) {
			if n == "judge" || below(n, seen) {
				return true
			}
		}
		return false
	}
	found := 0
	for name, j := range w.Jobs {
		if !below(name, map[string]bool{}) {
			continue
		}
		found++
		if strings.Contains(strings.ReplaceAll(j.If, "!cancelled()", ""), "success()") {
			t.Errorf("job %s hangs below judge and its if uses success(): %q", name, j.If)
		}
	}
	if found == 0 {
		t.Fatal("no job hangs below judge; the check checks nothing")
	}
}

// TestR006KeysJobReadsRailwayOnOneStep proves R-006 and R-040 for the `keys`
// job (OQ-086): a push to main only, in `production`; the Railway key on the
// one step that runs `keys check` against Railway, and nowhere else.
func TestR006KeysJobReadsRailwayOnOneStep(t *testing.T) {
	j := load(t).Jobs["keys"]
	if j == nil {
		t.Fatal("job keys is missing")
	}
	if !strings.Contains(j.If, pushToMain) || j.Environment != "production" || len(j.Env) > 0 {
		t.Errorf("if %q, environment %v, job env %v", j.If, j.Environment, j.Env)
	}
	keyed := 0
	for _, s := range j.Steps {
		for k, v := range s.Env {
			if !strings.Contains(v, "secrets.") {
				continue
			}
			keyed++
			if k != "RAILWAY_API_TOKEN" || v != "${{ secrets.RAILWAY_API_TOKEN }}" {
				t.Errorf("step %q is given %s = %q", s.Name, k, v)
			}
			if !strings.HasPrefix(s.Run, "platformctl keys check --railway-project ") || !strings.Contains(s.Run, "--railway-environment ") {
				t.Errorf("the keyed step runs %q", s.Run)
			}
		}
		if strings.Contains(s.Run, "${{") {
			t.Errorf("step %q: a run text holds an expression", s.Name)
		}
	}
	if keyed != 1 || secretRefs(j.raw) != 1 {
		t.Errorf("%d keyed steps, %d secrets named; want 1 and 1", keyed, secretRefs(j.raw))
	}
}

// TestR018StorePathsCoverTheModelConfig proves R-018's "when the change is
// applied": the `changed` job's `store` output comes from the deploy
// script's `paths`, which must name the model configuration and the code
// that renders it, so a change to either runs the `cloudflare-*` jobs and
// is applied (T-16).
func TestR018StorePathsCoverTheModelConfig(t *testing.T) {
	raw, err := os.ReadFile("../../scripts/deploy-count-store.sh")
	if err != nil {
		t.Fatal(err)
	}
	m := regexp.MustCompile(`(?m)^PATHS="([^"]*)"$`).FindStringSubmatch(string(raw))
	if m == nil {
		t.Fatal("no PATHS line in deploy-count-store.sh")
	}
	paths := strings.Fields(m[1])
	for _, want := range []string{
		"platform/store", "platform/config", "platform/scripts/deploy-count-store.sh",
		"platform/internal/gatewayconfig", "platform/cmd/platformctl/gateway_render.go",
	} {
		if !slices.Contains(paths, want) {
			t.Errorf("PATHS %v lacks %s", paths, want)
		}
	}
	w := load(t)
	if !strings.Contains(w.Jobs["changed"].raw, "deploy-count-store.sh paths") {
		t.Error("the changed job does not read the script's paths")
	}
}

// TestR004GateNeedsEveryJob proves R-004: `gate`, the one required check,
// waits for every job, the count store jobs included, and runs always; and
// the production deploy's own `if:` is unchanged by them.
func TestR004GateNeedsEveryJob(t *testing.T) {
	w := load(t)
	g := w.Jobs["gate"]
	if g == nil || g.If != "always()" {
		t.Fatalf("gate job missing or its if is not always()")
	}
	for name := range w.Jobs {
		if name != "gate" && !slices.Contains(needs(g), name) {
			t.Errorf("gate does not need %s", name)
		}
	}
	d := w.Jobs["deploy"]
	if d == nil {
		t.Fatal("deploy job missing")
	}
	for _, n := range []string{"changed", "secrets", "checks", "tests", "keys", "evals"} {
		if !slices.Contains(needs(d), n) {
			t.Errorf("deploy does not need %s", n)
		}
	}
}

// TestR004EvalsTestsRunInTheTestsMatrix proves R-004 and R-005 for the tests
// of `evals`, the harness an eval run goes through (ADR-0008, item 7): `evals`
// has its own description with a test command, so the `tests` matrix runs
// them like any project's, and the stand-in job `tests (evals harness)` is
// gone. No job runs the harness's test command by itself.
func TestR004EvalsTestsRunInTheTestsMatrix(t *testing.T) {
	w := load(t)
	if w.Jobs["harness-tests"] != nil {
		t.Error("job harness-tests is still there; evals has its own description")
	}
	for name, j := range w.Jobs {
		for _, s := range j.Steps {
			if strings.Contains(s.Run, "evals/bin/test.sh") {
				t.Errorf("job %s runs evals/bin/test.sh itself; the tests matrix runs it", name)
			}
		}
	}
	raw, err := os.ReadFile("../../../evals/platform.yaml")
	if err != nil {
		t.Fatalf("evals has no description: %v", err)
	}
	for _, want := range []string{"project: evals", "target: none", "tests: "} {
		if !strings.Contains(string(raw), want) {
			t.Errorf("evals/platform.yaml has no %q", want)
		}
	}
}

// TestR005EvalJobKeepsKeysToOneStep proves R-005, R-006 and R-040 for the
// `evals` job (OQ-064 (a), OQ-072): only a push to main in `development`;
// it asks first whether the project names an eval command, and every later
// step depends on the answer; installing holds no secret; exactly one step
// reads secrets, and each of them is written out by name, a project's
// database addresses only for that project; Python is 3.12.
func TestR005EvalJobKeepsKeysToOneStep(t *testing.T) {
	checkEvalJob(t, "evals", "${{ matrix.project }}", "evals-dev-${{ matrix.project }}", map[string]string{
		"DATABASE_URL":        "${{ matrix.project == 'ask-boris' && secrets.ASK_BORIS_DATABASE_URL_DEV || '' }}",
		"DATABASE_WRITER_URL": "${{ matrix.project == 'ask-boris' && secrets.ASK_BORIS_DATABASE_WRITER_URL_DEV || '' }}",
	}, 5)
}

// TestR005EvalStepAllowsAStartBeforeTheHarness: a project's eval command
// may start what its eval set needs before it runs the harness (evals
// S-24; odoo-copilot starts Odoo, up to about 13 minutes cold), and the
// harness's 25 minutes count from its own start (evals R-023). So the keyed
// step allows 45 minutes and the job 15 more for checkout, installs and the
// image pulls (owner, 2026-12-09, "Yes, raise them").
func TestR005EvalStepAllowsAStartBeforeTheHarness(t *testing.T) {
	j := load(t).Jobs["evals"]
	if j == nil {
		t.Fatal("job evals is missing")
	}
	keyed := -1
	for _, s := range j.Steps {
		if strings.Contains(s.Run, "eval-step.sh") {
			keyed = s.TimeoutMinutes
		}
	}
	if keyed != 45 {
		t.Errorf("the eval step's timeout-minutes = %d, want 45", keyed)
	}
	if j.TimeoutMinutes < keyed+15 {
		t.Errorf("the job's timeout-minutes = %d, want at least %d", j.TimeoutMinutes, keyed+15)
	}
}

// TestR005JudgeJobKeepsKeysToOneStep proves the same for the judge
// measurement (ADR-0008, decision 3): the project `evals`, its own
// concurrency group, and no database.
func TestR005JudgeJobKeepsKeysToOneStep(t *testing.T) {
	checkEvalJob(t, "judge", "evals", "evals-dev-evals", nil, 3)
}

// secretRefs counts the secrets a job's text names, not the job `secrets`
// that a condition may name as `needs.secrets`.
func secretRefs(raw string) int {
	return strings.Count(raw, "secrets.") - strings.Count(raw, "needs.secrets.")
}

func checkEvalJob(t *testing.T, name, project, group string, database map[string]string, secrets int) {
	t.Helper()
	w := load(t)
	j := w.Jobs[name]
	if j == nil {
		t.Fatalf("job %s is missing", name)
	}
	if !strings.Contains(j.If, pushToMain) || j.Environment != "development" {
		t.Errorf("if %q, environment %v: want a push to main in development", j.If, j.Environment)
	}
	if len(j.Env) > 0 {
		t.Errorf("job-level env %v: keys go on the one step only", j.Env)
	}
	if j.TimeoutMinutes < 35 || j.TimeoutMinutes > 60 {
		t.Errorf("timeout-minutes = %d: the command needs its 25 minutes after the install", j.TimeoutMinutes)
	}
	// C011-14: one writer connection per database, so one eval run per
	// project at a time, and never a run cancelled to make room.
	if j.Concurrency["group"] != group || j.Concurrency["cancel-in-progress"] != false {
		t.Errorf("concurrency = %v, want group %s, cancel-in-progress false", j.Concurrency, group)
	}
	const whenNamed = "steps.has.outputs.command == 'true'"
	asked, keyed, installed := -1, -1, -1
	for i, s := range j.Steps {
		if strings.Contains(s.Run, "${{") {
			t.Errorf("step %q: a run text holds an expression", s.Name)
		}
		if s.ID == "has" {
			asked = i
			if !strings.Contains(s.Run, "--has-command") {
				t.Errorf("the step `has` does not ask platformctl: %q", s.Run)
			}
		}
		if asked >= 0 && i > asked && !strings.Contains(s.If, whenNamed) {
			t.Errorf("step %q runs without an eval command being named (if %q)", s.Name+s.Uses, s.If)
		}
		if strings.HasPrefix(s.Uses, "actions/setup-python@") && s.With["python-version"] != "3.12" {
			t.Errorf("python-version = %v, want 3.12", s.With["python-version"])
		}
		if strings.Contains(s.Run, "install.sh") {
			installed = i
		}
		holds := false
		for _, v := range s.Env {
			if strings.Contains(v, "secrets.") {
				holds = true
			}
		}
		for _, v := range s.With {
			if text, ok := v.(string); ok && strings.Contains(text, "secrets.") {
				t.Errorf("step %q passes a secret to an action", s.Name+s.Uses)
			}
		}
		if !holds {
			continue
		}
		if keyed >= 0 {
			t.Errorf("a second step reads secrets: %q", s.Name)
		}
		keyed = i
		want := map[string]string{
			"PROJECT":                  project,
			"PLATFORM_ENVIRONMENT":     "development",
			"CLOUDFLARE_GATEWAY_TOKEN": "${{ secrets.CLOUDFLARE_GATEWAY_TOKEN }}",
			"COUNT_STORE_SECRET":       "${{ secrets.COUNT_STORE_SECRET }}",
			"GRAFANA_OTLP_TOKEN":       "${{ secrets.GRAFANA_OTLP_TOKEN }}",
		}
		for k, v := range database {
			want[k] = v
		}
		for k, v := range want {
			if s.Env[k] != v {
				t.Errorf("keyed step env %s = %q, want %q", k, s.Env[k], v)
			}
		}
		for k, v := range s.Env {
			settings := map[string]bool{"PLATFORM_GATEWAY_URL": true, "PLATFORM_COUNT_STORE_URL": true,
				"OTEL_EXPORTER_OTLP_ENDPOINT": true, "OTEL_EXPORTER_OTLP_PROTOCOL": true, "GRAFANA_INSTANCE_ID": true}
			if _, known := want[k]; !known && !settings[k] {
				t.Errorf("keyed step has an env %s the test does not know", k)
			}
			if strings.Contains(v, "toJSON(secrets)") || strings.Contains(v, "secrets[") {
				t.Errorf("env %s takes secrets wholesale or by a computed name: %q", k, v)
			}
			if strings.Contains(v, "PROD") {
				t.Errorf("env %s names a production secret in the development job: %q", k, v)
			}
		}
		if !strings.Contains(s.Env["PLATFORM_GATEWAY_URL"], "/portfolio-dev") ||
			!strings.Contains(s.Env["PLATFORM_COUNT_STORE_URL"], "counts-dev") {
			t.Errorf("the keyed step does not point at the development gateway and count store")
		}
		if s.Run != `bash platform/scripts/eval-step.sh "$PROJECT"` {
			t.Errorf("the keyed step runs %q", s.Run)
		}
	}
	if asked < 0 || installed < 0 || keyed < 0 || !(asked < installed && installed < keyed) {
		t.Errorf("want ask (%d), then install (%d), then the keyed step (%d)", asked, installed, keyed)
	}
	if secretRefs(j.raw) != secrets {
		t.Errorf("the job names %d secrets, want %d", secretRefs(j.raw), secrets)
	}
}

// TestR042EvalStepBuildsTheHeaderAndDropsTheToken proves C-002 and R-042 for
// platform/scripts/eval-step.sh: the header Grafana expects is built from
// the instance ID and the token, masked in GitHub's log, the raw token is
// not in the eval command's environment, and without a token no header is
// set and nothing is sent.
func TestR042EvalStepBuildsTheHeaderAndDropsTheToken(t *testing.T) {
	bin := t.TempDir()
	// A platformctl that prints the environment the eval command would get.
	fake := "#!/bin/sh\necho \"args=$*\"\necho \"headers=$OTEL_EXPORTER_OTLP_HEADERS\"\necho \"endpoint=$OTEL_EXPORTER_OTLP_ENDPOINT\"\necho \"token=${GRAFANA_OTLP_TOKEN:-unset}\"\n"
	if err := os.WriteFile(bin+"/platformctl", []byte(fake), 0o755); err != nil {
		t.Fatal(err)
	}
	run := func(env ...string) string {
		cmd := exec.Command("bash", "../../scripts/eval-step.sh", "ask-boris")
		cmd.Env = append([]string{"PATH=" + bin + ":" + os.Getenv("PATH"), "OTEL_EXPORTER_OTLP_ENDPOINT=https://otlp.example/otlp"}, env...)
		out, err := cmd.CombinedOutput()
		if err != nil {
			t.Fatalf("%v: %s", err, out)
		}
		return string(out)
	}
	out := run("GRAFANA_OTLP_TOKEN=glc_test-token", "GRAFANA_INSTANCE_ID=1950583")
	basic := base64.StdEncoding.EncodeToString([]byte("1950583:glc_test-token"))
	for _, want := range []string{"::add-mask::" + basic, "args=run evals ask-boris",
		"headers=Authorization=Basic%20" + basic, "endpoint=https://otlp.example/otlp", "token=unset"} {
		if !strings.Contains(out, want) {
			t.Errorf("output lacks %q:\n%s", want, out)
		}
	}
	if strings.Index(out, "::add-mask::") > strings.Index(out, "headers=") {
		t.Error("the header was printed before it was masked")
	}
	out = run("GRAFANA_INSTANCE_ID=1950583")
	if !strings.Contains(out, "headers=\n") || !strings.Contains(out, "endpoint=\n") || !strings.Contains(out, "sends no telemetry") {
		t.Errorf("without a token no header and no endpoint:\n%s", out)
	}
}

// TestR005JudgeComesBeforeTheOtherEvalJobs proves ADR-0008's order
// (decisions 2, 5 and 6; evals P-004 (c), P-010 (5)): the judge job runs only
// when `changed` lists `evals`; its publish only when it was not skipped; the
// `evals` and `publish` matrices take the projects without `evals` and the
// `evals` matrix waits for both, running when each succeeded or was skipped
// and not otherwise; gate and deploy need both; and the judge job installs
// the harness alone.
func TestR005JudgeComesBeforeTheOtherEvalJobs(t *testing.T) {
	w := load(t)
	judge, pj, ev, pub, ch := w.Jobs["judge"], w.Jobs["publish-judge"], w.Jobs["evals"], w.Jobs["publish"], w.Jobs["changed"]
	if judge == nil || pj == nil || ev == nil || pub == nil || ch == nil {
		t.Fatal("a job is missing")
	}
	if !strings.Contains(judge.If, "contains(fromJSON(needs.changed.outputs.projects), 'evals')") {
		t.Errorf("judge if %q: want it only when changed lists evals", judge.If)
	}
	if !slices.Contains(needs(pj), "judge") || !strings.Contains(pj.If, "needs.judge.result != 'skipped'") {
		t.Errorf("publish-judge needs %v, if %q: want it after judge, not after a skipped one", needs(pj), pj.If)
	}
	for _, n := range []string{"judge", "publish-judge"} {
		if !slices.Contains(needs(ev), n) {
			t.Errorf("evals does not need %s", n)
		}
		ok := "(needs." + n + ".result == 'success' || needs." + n + ".result == 'skipped')"
		if !strings.Contains(ev.If, ok) {
			t.Errorf("evals if does not run only after %s succeeded or was skipped: %q", n, ev.If)
		}
		for _, other := range []string{"deploy", "gate"} {
			if !slices.Contains(needs(w.Jobs[other]), n) {
				t.Errorf("%s does not need %s", other, n)
			}
		}
	}
	if !strings.Contains(ev.If, "!cancelled()") {
		t.Errorf("evals if %q: a skipped judge would skip it without !cancelled()", ev.If)
	}
	for _, need := range []string{"changed", "secrets", "checks", "tests"} {
		if !strings.Contains(ev.If, "needs."+need+".result == 'success'") {
			t.Errorf("evals if %q: with !cancelled() it must ask that %s succeeded", ev.If, need)
		}
	}
	for name, j := range map[string]*job{"evals": ev, "publish": pub} {
		if !strings.Contains(j.raw, "fromJSON(needs.changed.outputs.eval_projects)") ||
			strings.Contains(j.raw, "fromJSON(needs.changed.outputs.projects)") {
			t.Errorf("the %s matrix does not take the projects without evals", name)
		}
	}
	if !strings.Contains(ch.raw, `map(select(. != "evals"))`) || !strings.Contains(ch.raw, "eval_projects") {
		t.Error("changed does not give the projects without evals")
	}
	for _, s := range judge.Steps {
		if strings.Contains(s.Run, "install.sh") && s.Run != "" && strings.Contains(s.Run, "PROJECT") {
			t.Errorf("the judge job installs a project, not the harness alone: %q", s.Run)
		}
		if strings.Contains(s.Run, "EVALS_KIND=") && !strings.Contains(s.Run, "EVALS_KIND=judge_agreement") {
			t.Errorf("the judge job's kind is not judge_agreement: %q", s.Run)
		}
	}
	if !strings.Contains(judge.raw, "EVALS_KIND=judge_agreement") {
		t.Error("the judge job never sets EVALS_KIND=judge_agreement")
	}
}
