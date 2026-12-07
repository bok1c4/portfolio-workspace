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
	checkScheduled(t, dailyPath, "vars.PLATFORM_DAILY_ENABLED == 'true'", map[string]string{
		"platformctl railway verify ": "RAILWAY_API_TOKEN",
		"platformctl purge ":          "COUNT_STORE_SECRET",
		"platformctl database usage ": "NEON_API_KEY",
	})
	// The purge has nothing to delete until the production store exists.
	w := loadWorkflow(t, dailyPath)
	if !strings.Contains(w.Jobs["purge"].If, "vars.PLATFORM_STORE_PROD_ENABLED == 'true'") {
		t.Error("purge must wait for the production store's switch")
	}
}

// TestR026WeeklyWorkflowKeepsItsKeyToOneStep proves the same for the
// weekly workflow, whose one job is the sleep test (R-026).
func TestR026WeeklyWorkflowKeepsItsKeyToOneStep(t *testing.T) {
	checkScheduled(t, "../../../.github/workflows/weekly.yml", "vars.PLATFORM_WEEKLY_ENABLED == 'true'", map[string]string{
		"platformctl railway sleep-test ": "RAILWAY_API_TOKEN",
	})
}

// TestR030MonthlyWorkflowKeepsItsKeyToOneStep proves the same for the
// monthly cost record (R-030, T-19), which also waits for the production
// store.
func TestR030MonthlyWorkflowKeepsItsKeyToOneStep(t *testing.T) {
	path := "../../../.github/workflows/monthly.yml"
	checkScheduled(t, path, "vars.PLATFORM_MONTHLY_ENABLED == 'true'", map[string]string{
		"platformctl record ": "COUNT_STORE_SECRET",
	})
	if !strings.Contains(loadWorkflow(t, path).Jobs["record"].If, "vars.PLATFORM_STORE_PROD_ENABLED == 'true'") {
		t.Error("the record must wait for the production store's switch")
	}
}

func loadWorkflow(t *testing.T, path string) workflow {
	t.Helper()
	raw, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	var w workflow
	if err := yaml.Unmarshal(raw, &w); err != nil {
		t.Fatal(err)
	}
	return w
}

// environmentOf is the one GitHub environment each key a scheduled job may
// read lives in.
var environmentOf = map[string]string{
	"RAILWAY_API_TOKEN":  "production",
	"COUNT_STORE_SECRET": "production",
	"NEON_API_KEY":       "development",
}

// checkScheduled holds a scheduled workflow to the rules of its header:
// switch is the condition every job needs; keyed maps the start of each
// command a keyed step may run to the one secret that step may read. Every
// command must appear once.
func checkScheduled(t *testing.T, path, switchCond string, keyed map[string]string) {
	t.Helper()
	raw, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	w := loadWorkflow(t, path)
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
	if strings.Count(string(raw), "secrets.") != len(keyed) {
		t.Errorf("the workflow names %d secrets, want %d", strings.Count(string(raw), "secrets."), len(keyed))
	}
	ran := map[string]int{}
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
			matched := ""
			for prefix := range keyed {
				if strings.HasPrefix(s.Run, prefix) {
					matched = prefix
				}
			}
			if matched == "" {
				t.Errorf("a step with a key runs %q", s.Run)
				continue
			}
			secret := keyed[matched]
			if len(s.Env) != 1 || s.Env[secret] != "${{ secrets."+secret+" }}" {
				t.Errorf("step %q env %v: only %s", s.Run, s.Env, secret)
			}
			if want := environmentOf[secret]; j.Environment != want {
				t.Errorf("job %s reads %s, which lives in %s; environment %v", name, secret, want, j.Environment)
			}
			ran[matched]++
		}
	}
	for prefix := range keyed {
		if ran[prefix] != 1 {
			t.Errorf("%d steps run %q, want 1", ran[prefix], prefix)
		}
	}
}
