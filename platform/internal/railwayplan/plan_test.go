package railwayplan

import (
	"encoding/json"
	"reflect"
	"strings"
	"testing"

	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
)

func loaded(project, target string, budget *int) description.Loaded {
	return description.Loaded{
		Path:   project + "/platform.yaml",
		Folder: project,
		Desc: &description.Description{
			SchemaVersion: 1, Project: project, Service: project + "-svc",
			Target: target, Tests: "make test", MemoryBudgetMB: budget,
		},
	}
}

func ptr(n int) *int { return &n }

// TestR026PlanSaysSleepingOn proves R-026: every printed plan says sleeping
// when idle is on, and "Wait for CI" is on.
func TestR026PlanSaysSleepingOn(t *testing.T) {
	plans := Build([]description.Loaded{loaded("alpha", "railway", ptr(64))})
	if len(plans) != 1 || !plans[0].Sleeping || !plans[0].WaitForCI {
		t.Fatalf("got %+v", plans)
	}
	text := Text(plans)
	if !strings.Contains(text, "sleeping:       on") || !strings.Contains(text, "wait for CI:    on") {
		t.Errorf("sleeping and wait for CI must read on:\n%s", text)
	}
}

// TestR001PlanListsTheHandTypedSettings proves R-001 (and the design's
// "Railway rules"): service name, root folder, watch paths, branch, no volume,
// no database and the memory budget are all printed.
func TestR001PlanListsTheHandTypedSettings(t *testing.T) {
	p := Build([]description.Loaded{loaded("alpha", "railway", ptr(64))})[0]
	want := Plan{
		Project: "alpha", Service: "alpha-svc", RootFolder: "alpha",
		WatchPaths: []string{"alpha/**", "platform/lib/**"},
		Branch:     "main", Sleeping: true, WaitForCI: true,
		Volume: false, Database: false, MemoryBudgetMB: 64,
	}
	if !reflect.DeepEqual(p, want) {
		t.Fatalf("got %+v\nwant %+v", p, want)
	}
	text := Text([]Plan{p})
	for _, frag := range []string{"service name:   alpha-svc", "root folder:    alpha", "alpha/**", "platform/lib/**",
		"branch:         main", "volume:         none", "database:       none", "memory budget:  64 MB"} {
		if !strings.Contains(text, frag) {
			t.Errorf("text lacks %q:\n%s", frag, text)
		}
	}
}

// TestR028PlanOnlyCoversRailwayAndIsSorted proves R-028: only Railway
// descriptions get a plan, in a stable order by project, each with its budget.
func TestR028PlanOnlyCoversRailwayAndIsSorted(t *testing.T) {
	plans := Build([]description.Loaded{
		loaded("zeta", "railway", ptr(10)),
		loaded("web", "vercel", nil),
		loaded("alpha", "railway", ptr(20)),
	})
	if len(plans) != 2 || plans[0].Project != "alpha" || plans[1].Project != "zeta" {
		t.Fatalf("got %+v", plans)
	}
	if plans[0].MemoryBudgetMB != 20 || plans[1].MemoryBudgetMB != 10 {
		t.Errorf("budgets wrong: %+v", plans)
	}
}

// TestR026PlanJSONHasSleepingTrue proves R-026 for machines: the JSON form
// carries sleeping true and a stable field set.
func TestR026PlanJSONHasSleepingTrue(t *testing.T) {
	raw, err := JSON(Build([]description.Loaded{loaded("alpha", "railway", ptr(64))}))
	if err != nil {
		t.Fatal(err)
	}
	var got []map[string]any
	if err := json.Unmarshal(raw, &got); err != nil {
		t.Fatal(err)
	}
	if len(got) != 1 || got[0]["sleeping"] != true || got[0]["wait_for_ci"] != true ||
		got[0]["branch"] != "main" || got[0]["memory_budget_mb"] != float64(64) ||
		got[0]["root_folder"] != "alpha" || got[0]["volume"] != false || got[0]["database"] != false {
		t.Fatalf("got %v", got)
	}
	if empty, _ := JSON(nil); strings.TrimSpace(string(empty)) != "[]" {
		t.Errorf("no plans must be [], got %q", empty)
	}
}

// TestR001APlanForARootBuild proves ADR-0009: a description with
// `build_paths` is built from the repository's root, from the project's
// Dockerfile, and watched at its folder and those paths only.
func TestR001APlanForARootBuild(t *testing.T) {
	l := loaded("ask-boris", "railway", ptr(256))
	l.Desc.BuildPaths = []string{"platform/lib/python/**", "platform/config/**", "evals/harness/requirements.lock"}
	p := Build([]description.Loaded{l})[0]
	if p.RootFolder != RepositoryRoot || p.DockerfilePath != "ask-boris/Dockerfile" {
		t.Fatalf("root %q, Dockerfile %q", p.RootFolder, p.DockerfilePath)
	}
	want := []string{"ask-boris/**", "platform/lib/python/**", "platform/config/**", "evals/harness/requirements.lock"}
	if !reflect.DeepEqual(p.WatchPaths, want) {
		t.Fatalf("watch paths %v, want %v", p.WatchPaths, want)
	}
	text := Text([]Plan{p})
	for _, frag := range []string{"root folder:    /\n", "dockerfile:     ask-boris/Dockerfile", "evals/harness/requirements.lock"} {
		if !strings.Contains(text, frag) {
			t.Errorf("text lacks %q:\n%s", frag, text)
		}
	}
	if plain := Text(Build([]description.Loaded{loaded("alpha", "railway", ptr(64))})); strings.Contains(plain, "dockerfile:") {
		t.Errorf("a plan without build_paths prints a Dockerfile:\n%s", plain)
	}
}
