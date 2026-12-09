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
		"PLATFORM_ENVIRONMENT=production \"$EVALS_VENV/bin/python\" -m ask_boris.question_log purge": "DATABASE_WRITER_URL=ASK_BORIS_DATABASE_WRITER_URL_PROD",
	})
	// The purge has nothing to delete until the production store exists.
	w := loadWorkflow(t, dailyPath)
	if !strings.Contains(w.Jobs["purge"].If, "vars.PLATFORM_STORE_PROD_ENABLED == 'true'") {
		t.Error("purge must wait for the production store's switch")
	}
}

// TestR084DailyPurgeRunsTheAgreedCommandWithOneKey proves R-084 and
// C011-23 for the workflow (T-55; design-databases.md, "The daily purge"):
// the job needs main, the daily switch and its own; it runs in
// `production`; it installs ask-boris as the release does, with no secret;
// the one keyed step runs the agreed command from ask-boris/ with only the
// writer address and PLATFORM_ENVIRONMENT=production; and it stops at 10
// minutes, the keyed step at 5. The schedule, the read-only token, the
// pinned actions and the one secret on the one step are
// TestR026DailyWorkflowKeepsItsKeyToOneStep's.
func TestR084DailyPurgeRunsTheAgreedCommandWithOneKey(t *testing.T) {
	j := loadWorkflow(t, dailyPath).Jobs["question-log-purge"]
	if j == nil {
		t.Fatal("no job question-log-purge in daily.yml")
	}
	if !strings.Contains(j.If, "vars.PLATFORM_QUESTION_LOG_PURGE_ENABLED == 'true'") {
		t.Errorf("if %q: the job needs its own switch", j.If)
	}
	if j.Environment != "production" {
		t.Errorf("environment = %v, want production", j.Environment)
	}
	if j.TimeoutMinutes != 10 {
		t.Errorf("timeout-minutes = %d, want 10", j.TimeoutMinutes)
	}
	const command = `PLATFORM_ENVIRONMENT=production "$EVALS_VENV/bin/python" -m ask_boris.question_log purge`
	installed, keyed := -1, -1
	for i, s := range j.Steps {
		if strings.Contains(s.Run, "sh evals/bin/install.sh ask-boris") {
			installed = i
			if len(s.Env) != 0 {
				t.Errorf("the install step has env %v, want none", s.Env)
			}
		}
		if strings.Contains(s.Run, "question_log") {
			if keyed != -1 {
				t.Error("two steps run question_log")
			}
			keyed = i
			if strings.TrimSpace(s.Run) != command {
				t.Errorf("run = %q, want %q", s.Run, command)
			}
			if s.WorkingDirectory != "ask-boris" {
				t.Errorf("working-directory = %q, want ask-boris", s.WorkingDirectory)
			}
			if s.TimeoutMinutes != 5 {
				t.Errorf("the keyed step's timeout-minutes = %d, want 5", s.TimeoutMinutes)
			}
		}
	}
	if installed == -1 || keyed == -1 || installed > keyed {
		t.Errorf("install at step %d, purge at step %d: want the install first", installed, keyed)
	}
	if j.Steps[keyed].Env["DATABASE_WRITER_URL"] != "${{ secrets.ASK_BORIS_DATABASE_WRITER_URL_PROD }}" {
		t.Errorf("the purge step's env = %v", j.Steps[keyed].Env)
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

	"ASK_BORIS_DATABASE_WRITER_URL_PROD": "production",
}

// checkScheduled holds a scheduled workflow to the rules of its header:
// switch is the condition every job needs; keyed maps the start of each
// command a keyed step may run to the one secret that step may read, as
// SECRET (read under its own name) or VAR=SECRET (handed over as VAR, as
// C-011 names the writer address). Every command must appear once.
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
			envName, secret, renamed := strings.Cut(keyed[matched], "=")
			if !renamed {
				secret = envName
			}
			if len(s.Env) != 1 || s.Env[envName] != "${{ secrets."+secret+" }}" {
				t.Errorf("job %s, step %q env %v: only %s as %s", name, s.Run, s.Env, secret, envName)
			}
			if want := environmentOf[secret]; want == "" || j.Environment != want {
				t.Errorf("job %s reads %s, which lives in %q; environment %v", name, secret, want, j.Environment)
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
