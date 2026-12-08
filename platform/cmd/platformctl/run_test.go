package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// runDesc writes a valid Railway description for project with the given test
// command and, when evals is not empty, an evals command.
func runDesc(t *testing.T, root, project, tests, evals string) {
	t.Helper()
	body := "schema_version: 1\nproject: " + project + "\nservice: " + project +
		"\ntarget: railway\nmemory_budget_mb: 32\ntests: '" + tests + "'\n"
	if evals != "" {
		body += "evals: '" + evals + "'\n"
	}
	writeDesc(t, root, project, body)
}

func runCmd(t *testing.T, what, root, project string) (int, string, string) {
	t.Helper()
	return exec(t, "run", what, project, "--root", root, "--schema", schemaFile)
}

// TestR004RunTestsExitsWithTheCommandStatus proves R-004: the project's test
// command decides the status, so a failing run fails the gate.
func TestR004RunTestsExitsWithTheCommandStatus(t *testing.T) {
	for _, c := range []struct {
		cmd  string
		want int
	}{{"true", 0}, {"false", 1}, {"exit 3", 3}} {
		root := t.TempDir()
		runDesc(t, root, "alpha", c.cmd, "")
		if status, _, _ := runCmd(t, "tests", root, "alpha"); status != c.want {
			t.Errorf("tests %q: status %d, want %d", c.cmd, status, c.want)
		}
	}
}

// TestR004RunTestsStreamsOutputFromTheProjectFolder proves R-004: the command
// runs with the project's folder as its working directory, and both of its
// output streams reach the caller.
func TestR004RunTestsStreamsOutputFromTheProjectFolder(t *testing.T) {
	root := t.TempDir()
	runDesc(t, root, "alpha", "pwd; echo to-stderr >&2", "")
	status, out, errs := runCmd(t, "tests", root, "alpha")
	want, err := filepath.EvalSymlinks(filepath.Join(root, "alpha"))
	if err != nil {
		t.Fatal(err)
	}
	if status != 0 || strings.TrimSpace(out) != want || !strings.Contains(errs, "to-stderr") {
		t.Fatalf("status %d, out %q, err %q, want dir %q", status, out, errs, want)
	}
}

// TestR004RunTestsMissingDescriptionFails proves R-004: a project with no
// description has no test command, which is a failure and not a pass.
func TestR004RunTestsMissingDescriptionFails(t *testing.T) {
	root := t.TempDir()
	status, out, _ := runCmd(t, "tests", root, "ghost")
	if status != 1 || !strings.Contains(out, "description is missing") {
		t.Fatalf("status %d, out %q", status, out)
	}
}

// TestR004RunTestsRefusesAPathAsProject proves R-004: PROJECT is a folder
// name, never a path that could leave the repository.
func TestR004RunTestsRefusesAPathAsProject(t *testing.T) {
	root := t.TempDir()
	status, _, errs := exec(t, "run", "tests", "../x", "--root", root, "--schema", schemaFile)
	if status != 2 || !strings.Contains(errs, "not a project name") {
		t.Fatalf("status %d, err %q", status, errs)
	}
}

// TestR004RunTestsNeedsExactlyOneProject proves R-004: usage error without one.
func TestR004RunTestsNeedsExactlyOneProject(t *testing.T) {
	root := t.TempDir()
	status, _, _ := exec(t, "run", "tests", "--root", root, "--schema", schemaFile)
	if status != 2 {
		t.Fatalf("status %d", status)
	}
}

// TestR005RunEvalsExitsWithTheCommandStatus proves R-005: a failing eval
// command fails the run with its status.
func TestR005RunEvalsExitsWithTheCommandStatus(t *testing.T) {
	for _, c := range []struct {
		cmd  string
		want int
	}{{"true", 0}, {"false", 1}, {"exit 3", 3}} {
		root := t.TempDir()
		runDesc(t, root, "alpha", "true", c.cmd)
		if status, _, _ := runCmd(t, "evals", root, "alpha"); status != c.want {
			t.Errorf("evals %q: status %d, want %d", c.cmd, status, c.want)
		}
	}
}

// TestR005RunEvalsWithNoEvalSetDoesNotBlock proves R-005: a project with no
// eval set prints that it has none and exits 0.
func TestR005RunEvalsWithNoEvalSetDoesNotBlock(t *testing.T) {
	root := t.TempDir()
	runDesc(t, root, "alpha", "false", "")
	status, out, _ := runCmd(t, "evals", root, "alpha")
	if status != 0 || !strings.Contains(out, "alpha has no eval set") {
		t.Fatalf("status %d, out %q", status, out)
	}
}

// TestR005RunEvalsInvalidDescriptionBlocks proves R-005: a description that
// cannot be read is never taken for "no eval set".
func TestR005RunEvalsInvalidDescriptionBlocks(t *testing.T) {
	root := t.TempDir()
	writeDesc(t, root, "alpha", "schema_version: 1\n")
	status, _, _ := runCmd(t, "evals", root, "alpha")
	if status != 1 {
		t.Fatalf("status %d", status)
	}
}

// TestR005HasCommandSaysWhetherAnEvalSetIsNamed proves R-005 for the gate's
// eval job: it can ask whether a project names an eval command without
// running anything, so no key is handed to a project that has none.
func TestR005HasCommandSaysWhetherAnEvalSetIsNamed(t *testing.T) {
	root := t.TempDir()
	runDesc(t, root, "alpha", "true", "exit 7")
	runDesc(t, root, "beta", "exit 7", "")
	for _, c := range []struct{ what, project, want string }{
		{"evals", "alpha", "true"}, {"evals", "beta", "false"}, {"tests", "beta", "true"},
	} {
		status, out, _ := exec(t, "run", c.what, c.project, "--has-command", "--root", root, "--schema", schemaFile)
		if status != 0 || strings.TrimSpace(out) != c.want {
			t.Errorf("%s %s --has-command: status %d, output %q, want 0 and %q", c.what, c.project, status, out, c.want)
		}
	}
}

// TestR083RunRelease proves R-083 for `platformctl run release`: it runs the
// project's release command from its folder and exits with its status; it
// says whether one is named without running it; and it refuses a project
// that names none, so a release is never taken as done when nothing ran.
func TestR083RunRelease(t *testing.T) {
	root := t.TempDir()
	runDesc(t, root, "alpha", "true", "")
	writeDesc(t, root, "alpha", "schema_version: 1\nproject: alpha\nservice: alpha\ntarget: railway\nmemory_budget_mb: 32\ntests: 'true'\nrelease: 'pwd; exit 4'\n")
	runDesc(t, root, "beta", "true", "")
	status, out, _ := runCmd(t, "release", root, "alpha")
	if status != 4 || !strings.HasSuffix(strings.TrimSpace(out), string(filepath.Separator)+"alpha") {
		t.Errorf("alpha: status %d, out %q; want 4 and the project's folder", status, out)
	}
	for _, c := range []struct{ project, want string }{{"alpha", "true"}, {"beta", "false"}} {
		status, out, _ := exec(t, "run", "release", c.project, "--has-command", "--root", root, "--schema", schemaFile)
		if status != 0 || strings.TrimSpace(out) != c.want {
			t.Errorf("%s --has-command: status %d, output %q, want 0 and %q", c.project, status, out, c.want)
		}
	}
	status, out, _ = runCmd(t, "release", root, "beta")
	if status != 1 || !strings.Contains(out, "names no release command") {
		t.Errorf("beta: status %d, out %q; want 1 and the refusal", status, out)
	}
}

// TestR061DatabaseUsageCommand proves the command around the reading: it
// takes the key from NEON_API_KEY, never prints it, and exits 0 within
// every limit and 1 with a warning or a failed reading.
func TestR061DatabaseUsageCommand(t *testing.T) {
	answers := map[string]string{
		"/projects/p": `{"project":{"active_time_seconds":360000,"synthetic_storage_size":30000000,` +
			`"consumption_period_start":"2026-12-01T00:00:00Z","consumption_period_end":"2027-01-01T00:00:00Z"}}`,
		"/projects/p/endpoints": `{"endpoints":[{"autoscaling_limit_max_cu":0.25}]}`,
	}
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Authorization") != "Bearer key-under-test" {
			w.WriteHeader(http.StatusUnauthorized)
			return
		}
		_, _ = w.Write([]byte(answers[r.URL.Path]))
	}))
	defer srv.Close()

	t.Setenv("NEON_API_KEY", "key-under-test")
	status, out, errOut := exec(t, "database", "usage", "--project", "p", "--api", srv.URL, "--now", "2026-12-16T12:00:00Z")
	if status != 0 || !strings.Contains(out, "25.00 of 100 compute-hours") || !strings.Contains(out, "within every limit") {
		t.Fatalf("status %d, output %q %q", status, out, errOut)
	}
	if strings.Contains(out+errOut, "key-under-test") {
		t.Fatal("the key was printed")
	}
	status, out, _ = exec(t, "database", "usage", "--project", "p", "--api", srv.URL, "--now", "2026-12-02T00:00:00Z")
	if status != 1 || !strings.Contains(out, "at this pace") {
		t.Fatalf("25 compute-hours in the first day must warn; status %d, %q", status, out)
	}

	t.Setenv("NEON_API_KEY", "wrong")
	status, out, _ = exec(t, "database", "usage", "--project", "p", "--api", srv.URL)
	if status != 1 || !strings.Contains(out, "HTTP 401") {
		t.Fatalf("a refused key must fail the reading; status %d, %q", status, out)
	}
	t.Setenv("NEON_API_KEY", "")
	if status, _, _ := exec(t, "database", "usage", "--project", "p"); status != 2 {
		t.Fatalf("no key: status %d, want 2", status)
	}
}

// TestR053PurgeAsksTheStoreAndChecksItsEnvironment proves the daily purge
// (R-053, T-19): it sends the secret only as a bearer token, prints what
// was deleted, fails on a refusal without quoting the store, and refuses an
// answer for another environment.
func TestR053PurgeAsksTheStoreAndChecksItsEnvironment(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodPost || r.URL.Path != "/v1/purge" {
			w.WriteHeader(http.StatusNotFound)
			return
		}
		if r.Header.Get("Authorization") != "Bearer store-secret" {
			w.WriteHeader(http.StatusUnauthorized)
			_, _ = w.Write([]byte(`{"env":"prod","error":"unauthorized"}`))
			return
		}
		_, _ = w.Write([]byte(`{"env":"prod","day":"2026-12-07","deleted":{"salts":1,"visitors":3,"reservations":12}}`))
	}))
	defer srv.Close()

	t.Setenv("COUNT_STORE_SECRET", "store-secret")
	status, out, errOut := exec(t, "purge", "--store", srv.URL, "--env", "prod")
	if status != 0 || !strings.Contains(out, "purged the prod store for 2026-12-07: reservations 12, salts 1, visitors 3") {
		t.Fatalf("status %d, %q %q", status, out, errOut)
	}
	if strings.Contains(out+errOut, "store-secret") {
		t.Fatal("the secret was printed")
	}
	if status, out, _ := exec(t, "purge", "--store", srv.URL, "--env", "dev"); status != 1 || !strings.Contains(out, "wrong address") {
		t.Fatalf("an answer for another environment must fail; status %d, %q", status, out)
	}
	t.Setenv("COUNT_STORE_SECRET", "wrong")
	if status, out, _ := exec(t, "purge", "--store", srv.URL, "--env", "prod"); status != 1 || !strings.Contains(out, "HTTP 401, unauthorized") {
		t.Fatalf("a refused secret must fail; status %d, %q", status, out)
	}
	t.Setenv("COUNT_STORE_SECRET", "")
	if status, _, _ := exec(t, "purge", "--store", srv.URL, "--env", "prod"); status != 2 {
		t.Fatalf("no secret: status %d, want 2", status)
	}
}

// TestR030RecordCommand proves the command on the repository's own key
// record and descriptions: offline it names every provider not measured;
// with the store it reads the month's peaks and writes the record, and the
// secret is never printed.
func TestR030RecordCommand(t *testing.T) {
	dir := t.TempDir()
	manualFile := filepath.Join(dir, "manual.yaml")
	writeFile := func(body string) {
		if err := os.WriteFile(manualFile, []byte(body), 0o600); err != nil {
			t.Fatal(err)
		}
	}
	writeFile("schema_version: 1\nmonths: {}\n")
	status, out, errOut := exec(t, "record", "--root", "../../..", "--month", "2026-12", "--manual", manualFile)
	if status != 1 || !strings.Contains(out, "railway: not measured for 2026-12") || !strings.Contains(out, "github") {
		t.Fatalf("status %d, %q %q", status, out, errOut)
	}

	every := "schema_version: 1\nmonths:\n  \"2026-12\":\n"
	for _, p := range []string{"cloudflare", "github", "grafana", "neon", "openrouter", "vercel"} {
		every += "    " + p + ": {usd: 0, entered_on: 2027-01-01}\n"
	}
	writeFile(every + "    railway: {usd: 5, usage_usd: 0.4, entered_on: 2027-01-01}\n")

	var written map[string]any
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Authorization") != "Bearer store-secret" {
			w.WriteHeader(http.StatusUnauthorized)
			return
		}
		switch {
		case r.Method == http.MethodGet && r.URL.Path == "/v1/month":
			_, _ = w.Write([]byte(`{"env":"prod","month":"2026-12","figures":[{"key":"memory_peak_mb.probe","value":9,"collected_on":"2026-12-28"}]}`))
		case r.Method == http.MethodPost && r.URL.Path == "/v1/record":
			_ = json.NewDecoder(r.Body).Decode(&written)
			_, _ = w.Write([]byte(`{"env":"prod","written":8}`))
		default:
			w.WriteHeader(http.StatusNotFound)
		}
	}))
	defer srv.Close()
	t.Setenv("COUNT_STORE_SECRET", "store-secret")
	status, out, errOut = exec(t, "record", "--root", "../../..", "--month", "2026-12", "--manual", manualFile, "--store", srv.URL, "--write")
	if status != 0 || !strings.Contains(out, "service probe    budget 32 MB, highest 9 MB") || !strings.Contains(out, "written to the prod store") {
		t.Fatalf("status %d, %q %q", status, out, errOut)
	}
	if strings.Contains(out+errOut, "store-secret") {
		t.Fatal("the secret was printed")
	}
	if written["month"] != "2026-12" || len(written["monthly"].([]any)) != 7 {
		t.Fatalf("written %v", written)
	}
	if status, _, _ := exec(t, "record", "--root", "../../..", "--write"); status != 2 {
		t.Fatalf("--write without --store: status %d, want 2", status)
	}
}
