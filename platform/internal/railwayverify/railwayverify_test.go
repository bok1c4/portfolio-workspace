package railwayverify

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/bok1c4/portfolio-workspace/platform/internal/railwayplan"
)

var probePlan = railwayplan.Plan{
	Project: "platform", Service: "probe", RootFolder: "platform",
	WatchPaths: []string{"platform/**", "platform/lib/**"}, Branch: "main",
	Sleeping: true, WaitForCI: true, MemoryBudgetMB: 32,
}

var askPlan = railwayplan.Plan{
	Project: "ask-boris", Service: "api", RootFolder: "ask-boris",
	WatchPaths: []string{"ask-boris/**", "platform/lib/**"}, Branch: "main",
	Sleeping: true, WaitForCI: true, MemoryBudgetMB: 256,
}

func five() *int { v := 5; return &v }
func ten() *int  { v := 10; return &v }

// The account as the confirm run of 2026-12-05 read it (OQ-063 (h)).
func goodAccount() Account {
	return Account{
		Services: []Service{{ID: "s1", Name: "probe", Sleeping: true,
			WatchPatterns: []string{"/platform/**", "/platform/lib/**"}, RootDirectory: "/platform"}},
		Triggers:  []Trigger{{ServiceID: "s1", Branch: "main", CheckSuites: true}},
		SoftLimit: five(), HardLimit: ten(),
	}
}

func joined(ps []Problem) string {
	var b strings.Builder
	for _, p := range ps {
		b.WriteString(p.String() + "\n")
	}
	return b.String()
}

// TestR026TheAccountAsItIsPasses proves R-026, R-027, R-031 and R-052 for
// the account as it was read: no problem, and a planned service that is
// not created yet is listed, not failed.
func TestR026TheAccountAsItIsPasses(t *testing.T) {
	r := Compare([]railwayplan.Plan{askPlan, probePlan}, goodAccount())
	if len(r.Problems) > 0 {
		t.Fatalf("want no problem, got %s", joined(r.Problems))
	}
	if len(r.NotCreated) != 1 || !strings.Contains(r.NotCreated[0], "api (ask-boris)") {
		t.Fatalf("not created = %v", r.NotCreated)
	}
}

// TestR026EachDifferenceIsNamedWithItsRule proves that every setting the
// plan fixes is compared, and each difference names its requirement.
func TestR026EachDifferenceIsNamedWithItsRule(t *testing.T) {
	cases := []struct {
		name   string
		change func(*Account)
		want   string
	}{
		{"sleeping off", func(a *Account) { a.Services[0].Sleeping = false }, "sleeping when idle is off (R-026)"},
		{"watch paths", func(a *Account) { a.Services[0].WatchPatterns = []string{"/platform/**"} }, "watch paths are"},
		{"root folder", func(a *Account) { a.Services[0].RootDirectory = "/" }, "root folder is"},
		{"an image", func(a *Account) { a.Services[0].Image = "postgres:18" }, "runs an image"},
		{"unknown service", func(a *Account) {
			a.Services = append(a.Services, Service{ID: "s2", Name: "Postgres", Sleeping: true})
		}, "Postgres: service on Railway that no description names"},
		{"a volume", func(a *Account) { a.Volumes = 1 }, "1 volume(s) on the project"},
		{"no wait for CI", func(a *Account) { a.Triggers[0].CheckSuites = false }, "\"Wait for CI\" is off"},
		{"another branch", func(a *Account) { a.Triggers[0].Branch = "dev" }, "deploys from branch \"dev\""},
		{"no trigger", func(a *Account) { a.Triggers = nil }, "no deploy trigger"},
		{"no alert", func(a *Account) { a.SoftLimit = nil }, "no usage alert is set (R-031)"},
		{"another alert", func(a *Account) { v := 4; a.SoftLimit = &v }, "the usage alert is at 4 USD, not 5 (R-031)"},
		{"no hard limit", func(a *Account) { a.HardLimit = nil }, "no hard limit is set (R-052)"},
		{"another hard limit", func(a *Account) { v := 50; a.HardLimit = &v }, "the hard limit is at 50 USD, not 10 (R-052)"},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			a := goodAccount()
			c.change(&a)
			got := joined(Compare([]railwayplan.Plan{probePlan}, a).Problems)
			if !strings.Contains(got, c.want) {
				t.Fatalf("want %q in\n%s", c.want, got)
			}
		})
	}
}

// fakeRailway answers the four queries the reading sends, as Railway did,
// and fails the test on anything but a query.
func fakeRailway(t *testing.T, override map[string]string) *httptest.Server {
	answers := map[string]string{
		"project(":         `{"data":{"project":{"workspaceId":"ws-1","services":{"edges":[{"node":{"id":"s1","name":"probe"}}]},"volumes":{"edges":[]}}}}`,
		"serviceInstance(": `{"data":{"serviceInstance":{"sleepApplication":true,"watchPatterns":["/platform/**","/platform/lib/**"],"rootDirectory":"/platform","dockerfilePath":"examples/probe/Dockerfile","source":{"image":null}}}}`,
		"environment(":     `{"data":{"environment":{"deploymentTriggers":{"edges":[{"node":{"branch":"main","checkSuites":true,"serviceId":"s1"}}]}}}}`,
		"workspace(":       `{"data":{"workspace":{"customer":{"usageLimit":{"softLimit":5,"hardLimit":10}}}}}`,
	}
	for k, v := range override {
		answers[k] = v
	}
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Authorization") != "Bearer test-token" {
			w.WriteHeader(http.StatusUnauthorized)
			return
		}
		raw, _ := io.ReadAll(r.Body)
		var req struct{ Query string }
		_ = json.Unmarshal(raw, &req)
		if !strings.HasPrefix(strings.TrimSpace(req.Query), "{") || strings.Contains(req.Query, "mutation") {
			t.Errorf("not a plain query: %q", req.Query)
		}
		for k, v := range answers {
			if strings.HasPrefix(strings.TrimSpace(req.Query), "{ "+k) {
				_, _ = w.Write([]byte(v))
				return
			}
		}
		t.Errorf("unexpected query %q", req.Query)
	}))
	t.Cleanup(s.Close)
	return s
}

const (
	projectID = "681ad1d9-6525-427b-af28-e371ef7ade2d"
	envID     = "92436f94-1411-4a12-b175-8fe06339449b"
)

// TestR026ReadsTheRecordedAnswers proves the reading on answers shaped as
// Railway gave them to the confirm run.
func TestR026ReadsTheRecordedAnswers(t *testing.T) {
	s := fakeRailway(t, nil)
	acc, err := Client{API: s.URL, Token: "test-token", Project: projectID, Environment: envID}.Read(context.Background())
	if err != nil {
		t.Fatal(err)
	}
	if r := Compare([]railwayplan.Plan{probePlan}, acc); len(r.Problems) > 0 {
		t.Fatalf("want no problem, got %s", joined(r.Problems))
	} // Read back on 2026-12-05 (OQ-063 (h)); the probe's is set by hand and
	// not in its plan, so only the reading is checked here (ADR-0009).
	if len(acc.Services) != 1 || acc.Services[0].DockerfilePath != "examples/probe/Dockerfile" {
		t.Errorf("Dockerfile path not read: %+v", acc.Services)
	}
}

// TestR026ARefusalIsAFailureThatSaysNoBody: a refused key, or a query
// Railway answers with errors, fails the reading without quoting Railway.
func TestR026ARefusalIsAFailureThatSaysNoBody(t *testing.T) {
	s := fakeRailway(t, nil)
	_, err := Client{API: s.URL, Token: "wrong", Project: projectID, Environment: envID}.Read(context.Background())
	if !errors.Is(err, ErrRead) || !strings.Contains(err.Error(), "HTTP 401") {
		t.Fatalf("got %v", err)
	}
	s = fakeRailway(t, map[string]string{"workspace(": `{"data":null,"errors":[{"message":"Not Authorized for ws-1"}]}`})
	_, err = Client{API: s.URL, Token: "test-token", Project: projectID, Environment: envID}.Read(context.Background())
	if !errors.Is(err, ErrRead) || strings.Contains(err.Error(), "ws-1") || !strings.Contains(err.Error(), "usage limits") {
		t.Fatalf("got %v", err)
	}
}

// TestR026IdsMustBeRailwayIds: nothing else is put into a query.
func TestR026IdsMustBeRailwayIds(t *testing.T) {
	_, err := Client{API: "http://127.0.0.1:1", Token: "t", Project: `x") { a } #`, Environment: envID}.Read(context.Background())
	if !errors.Is(err, ErrRead) {
		t.Fatalf("got %v", err)
	}
}

// TestR001ARootBuildIsComparedWithItsDockerfile proves ADR-0009 for the
// verification: a service built from the repository's root passes whether
// Railway reports the root folder as "/" or as nothing, and fails when its
// Dockerfile path or root folder differs from the plan.
func TestR001ARootBuildIsComparedWithItsDockerfile(t *testing.T) {
	plan := railwayplan.Plan{
		Project: "ask-boris", Service: "api", RootFolder: railwayplan.RepositoryRoot,
		DockerfilePath: "ask-boris/Dockerfile",
		WatchPaths:     []string{"ask-boris/**", "platform/lib/python/**", "platform/config/**", "evals/harness/requirements.lock"},
		Branch:         "main", Sleeping: true, WaitForCI: true, MemoryBudgetMB: 256,
	}
	account := func(root, dockerfile string) Account {
		a := goodAccount()
		a.Services = append(a.Services, Service{ID: "s2", Name: "api", Sleeping: true, RootDirectory: root,
			DockerfilePath: dockerfile,
			WatchPatterns:  []string{"/ask-boris/**", "/platform/lib/python/**", "/platform/config/**", "/evals/harness/requirements.lock"}})
		a.Triggers = append(a.Triggers, Trigger{ServiceID: "s2", Branch: "main", CheckSuites: true})
		return a
	}
	for _, root := range []string{"/", ""} {
		if ps := Compare([]railwayplan.Plan{probePlan, plan}, account(root, "ask-boris/Dockerfile")).Problems; len(ps) != 0 {
			t.Errorf("root %q: want no problem, got %s", root, joined(ps))
		}
	}
	got := joined(Compare([]railwayplan.Plan{probePlan, plan}, account("/", "Dockerfile")).Problems)
	if !strings.Contains(got, "api: Dockerfile path is \"Dockerfile\", the plan says \"ask-boris/Dockerfile\"") {
		t.Errorf("a wrong Dockerfile path is not reported:\n%s", got)
	}
	got = joined(Compare([]railwayplan.Plan{probePlan, plan}, account("/ask-boris", "ask-boris/Dockerfile")).Problems)
	if !strings.Contains(got, "api: root folder is \"ask-boris\"") {
		t.Errorf("a project root folder for a root build is not reported:\n%s", got)
	}
}
