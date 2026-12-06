package gateworkflow

import (
	"os"
	"regexp"
	"slices"
	"strings"
	"testing"

	"gopkg.in/yaml.v3"
)

const dailyPath = "../../../.github/workflows/daily.yml"

// TestR026DailyWorkflowKeepsItsKeyToOneStep proves R-026, R-040 and R-006
// for the daily workflow (T-18): a schedule and a start by hand only, a
// read-only token, every job on `main` behind the owner's switch, actions
// pinned, and the one secret, RAILWAY_API_TOKEN, on the one step that runs
// `platformctl railway verify`.
func TestR026DailyWorkflowKeepsItsKeyToOneStep(t *testing.T) {
	checkScheduled(t, dailyPath, "vars.PLATFORM_DAILY_ENABLED == 'true'", "platformctl railway verify ")
}

// TestR026WeeklyWorkflowKeepsItsKeyToOneStep proves the same for the
// weekly workflow, whose one job is the sleep test (R-026).
func TestR026WeeklyWorkflowKeepsItsKeyToOneStep(t *testing.T) {
	checkScheduled(t, "../../../.github/workflows/weekly.yml", "vars.PLATFORM_WEEKLY_ENABLED == 'true'", "platformctl railway sleep-test ")
}

// checkScheduled holds a scheduled workflow to the rules of its header:
// switch is the condition every job needs, command what the keyed step runs.
func checkScheduled(t *testing.T, path, switchCond, command string) {
	t.Helper()
	raw, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	var w workflow
	if err := yaml.Unmarshal(raw, &w); err != nil {
		t.Fatal(err)
	}
	var triggers []string
	for k := range w.On {
		triggers = append(triggers, k)
	}
	slices.Sort(triggers)
	if !slices.Equal(triggers, []string{"schedule", "workflow_dispatch"}) {
		t.Fatalf("triggers = %v, want schedule and workflow_dispatch only", triggers)
	}
	if len(w.Permissions) != 1 || w.Permissions["contents"] != "read" {
		t.Fatalf("permissions = %v, want contents: read only", w.Permissions)
	}
	pinned := regexp.MustCompile(`^[a-z0-9-]+/[a-z0-9-]+@[0-9a-f]{40}$`)
	if strings.Count(string(raw), "secrets.") != 1 {
		t.Errorf("the workflow names %d secrets, want 1", strings.Count(string(raw), "secrets."))
	}
	verified := false
	for name, j := range w.Jobs {
		if !strings.Contains(j.If, "github.ref == 'refs/heads/main'") ||
			!strings.Contains(j.If, switchCond) || strings.Contains(j.If, "||") {
			t.Errorf("job %s: if %q must require main and the switch", name, j.If)
		}
		if j.Permissions != nil || len(j.Env) > 0 {
			t.Errorf("job %s sets permissions or job-level env", name)
		}
		for _, s := range j.Steps {
			if s.Uses != "" && !strings.HasPrefix(s.Uses, "./") && !pinned.MatchString(s.Uses) {
				t.Errorf("job %s uses %q, not pinned", name, s.Uses)
			}
			if strings.HasPrefix(s.Uses, "actions/checkout@") && s.With["persist-credentials"] != false {
				t.Errorf("checkout without persist-credentials: false")
			}
			if strings.Contains(s.Run, "${{") {
				t.Errorf("a run text holds an expression: %q", s.Run)
			}
			if len(s.Env) == 0 {
				continue
			}
			if len(s.Env) != 1 || s.Env["RAILWAY_API_TOKEN"] != "${{ secrets.RAILWAY_API_TOKEN }}" {
				t.Errorf("step env %v: only RAILWAY_API_TOKEN", s.Env)
			}
			if !strings.HasPrefix(s.Run, command) {
				t.Errorf("the step with the key runs %q", s.Run)
			}
			if j.Environment != "production" {
				t.Errorf("the Railway key exists only in production; environment %v", j.Environment)
			}
			verified = true
		}
	}
	if !verified {
		t.Errorf("no step runs %q", command)
	}
}
