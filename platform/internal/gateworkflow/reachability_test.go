package gateworkflow

import (
	"os"
	"slices"
	"strings"
	"testing"
)

// TestR075ReachabilityWorkerJob proves R-075, R-081 and R-040 for the
// `cloudflare-reachability` job (design-stage-2.md, "Addition: reachability
// from a Cloudflare Worker", T-57): push to main only, behind its switch and
// a change to the Worker, in the development environment, after the checks,
// with the development deploy token on the script's step only and no key in
// any command text.
func TestR075ReachabilityWorkerJob(t *testing.T) {
	w := load(t)
	j := w.Jobs["cloudflare-reachability"]
	if j == nil {
		t.Fatal("job cloudflare-reachability is missing")
	}
	for _, want := range []string{"success()", pushToMain, "vars.PLATFORM_REACHABILITY_ENABLED == 'true'", "needs.changed.outputs.reachability == 'true'"} {
		if !strings.Contains(j.If, want) {
			t.Errorf("if %q lacks %q", j.If, want)
		}
	}
	for _, bad := range []string{"always()", "failure()", "pull_request", "||", "skipped", "cancelled()"} {
		if strings.Contains(j.If, bad) {
			t.Errorf("if %q contains %q", j.If, bad)
		}
	}
	for _, n := range []string{"changed", "secrets", "checks", "tests"} {
		if !slices.Contains(needs(j), n) {
			t.Errorf("needs %v lacks %s", needs(j), n)
		}
	}
	if j.Environment != "development" {
		t.Errorf("environment = %v, want development (R-081)", j.Environment)
	}
	if len(j.Env) > 0 {
		t.Errorf("job-level env %v: the key goes on the script's step only", j.Env)
	}
	withKey := 0
	for _, s := range j.Steps {
		if strings.HasPrefix(s.Uses, "actions/checkout@") && s.With["persist-credentials"] != false {
			t.Errorf("checkout without persist-credentials: false")
		}
		if strings.Contains(s.Run, "${{") {
			t.Errorf("a run text holds an expression: %q", s.Run)
		}
		if strings.Contains(s.Run, "npx") {
			t.Errorf("wrangler comes from the lock file, not npx: %q", s.Run)
		}
		if strings.Contains(s.Run, "npm ci") && (len(s.Env) > 0 || s.WorkingDirectory != "platform/reachability") {
			t.Errorf("npm ci must run in platform/reachability with no env, got %v in %q", s.Env, s.WorkingDirectory)
		}
		if len(s.Env) == 0 {
			continue
		}
		withKey++
		if len(s.Env) != 1 || s.Env["CLOUDFLARE_EDIT_TOKEN"] != "${{ secrets.CLOUDFLARE_EDIT_TOKEN }}" {
			t.Errorf("step env %v, want only CLOUDFLARE_EDIT_TOKEN from secrets", s.Env)
		}
		if s.Run != "bash platform/scripts/deploy-reachability.sh deploy" {
			t.Errorf("the keyed step runs %q", s.Run)
		}
	}
	if withKey != 1 {
		t.Errorf("%d steps hold the key, want exactly 1", withKey)
	}
	gate := w.Jobs["gate"]
	if gate == nil || !slices.Contains(needs(gate), "cloudflare-reachability") {
		t.Errorf("the gate job does not wait for cloudflare-reachability")
	}
}

// TestR075ReachabilityWorkflowIsByHandOnly proves that reachability.yml no
// longer runs on a schedule, so a missing GitHub run never stands for a
// check (OQ-097): the Worker's cron trigger does the checks.
func TestR075ReachabilityWorkflowIsByHandOnly(t *testing.T) {
	raw, err := os.ReadFile("../../../.github/workflows/reachability.yml")
	if err != nil {
		t.Fatal(err)
	}
	text := string(raw)
	if strings.Contains(text, "schedule:") || strings.Contains(text, "cron:") {
		t.Errorf("reachability.yml still has a schedule")
	}
	if !strings.Contains(text, "workflow_dispatch:") {
		t.Errorf("reachability.yml cannot be started by hand")
	}
	toml, err := os.ReadFile("../../reachability/wrangler.toml")
	if err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(string(toml), `crons = ["*/15 * * * *"]`) {
		t.Errorf("the Worker's cron trigger is not every 15 minutes (R-075)")
	}
	if strings.Contains(string(toml), "@") && !strings.Contains(string(toml), `SENDER = "reachability@bok1c4.com"`) {
		t.Errorf("wrangler.toml names an address other than the sender; the owner's is a secret (R-082)")
	}
}
