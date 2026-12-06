package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const modelsFile = "../../config/models.yaml"

// platformRoot makes a repository root holding platform's description and,
// unless config is "", its model configuration with config as its text.
func platformRoot(t *testing.T, config string) string {
	t.Helper()
	root := t.TempDir()
	writeDesc(t, root, "platform", "schema_version: 1\nproject: platform\nservice: platformctl\ntarget: railway\ntests: sh scripts/test.sh\nmemory_budget_mb: 64\n")
	if config != "" {
		dir := filepath.Join(root, "platform", "config")
		if err := os.MkdirAll(dir, 0o755); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(filepath.Join(dir, "models.yaml"), []byte(config), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	return root
}

func repoModels(t *testing.T) string {
	t.Helper()
	raw, err := os.ReadFile(modelsFile)
	if err != nil {
		t.Fatal(err)
	}
	return string(raw)
}

// TestR017GatewayRenderPrintsTheRoute proves R-017 at the command: the
// route is printed as JSON named portfolio, and twice the same.
func TestR017GatewayRenderPrintsTheRoute(t *testing.T) {
	status, out, errs := exec(t, "gateway", "render", "--config", modelsFile, "route", "dev")
	if status != 0 || errs != "" {
		t.Fatalf("status %d, err %q", status, errs)
	}
	var r struct {
		Name     string           `json:"name"`
		Elements []map[string]any `json:"elements"`
	}
	if err := json.Unmarshal([]byte(out), &r); err != nil || r.Name != "portfolio" || len(r.Elements) < 10 {
		t.Fatalf("route %q: %v", out, err)
	}
	_, again, _ := exec(t, "gateway", "render", "route", "dev", "--config", modelsFile)
	if again != out {
		t.Fatal("two renders differ")
	}
}

// TestR018GatewayRenderPrintsLimitsAndGateway proves R-018 at the command:
// the limits of each environment and its gateway's expected settings.
func TestR018GatewayRenderPrintsLimitsAndGateway(t *testing.T) {
	for env, share := range map[string]float64{"dev": 4000, "prod": 6000} {
		status, out, _ := exec(t, "gateway", "render", "--config", modelsFile, "limits", env)
		var body struct {
			Limits map[string]any `json:"limits"`
		}
		if status != 0 || json.Unmarshal([]byte(out), &body) != nil || body.Limits["share.workers-ai"] != share {
			t.Fatalf("%s: status %d, out %q", env, status, out)
		}
	}
	status, out, _ := exec(t, "gateway", "render", "--config", modelsFile, "gateway", "prod")
	if status != 0 || !strings.Contains(out, `"gateway": "portfolio-prod"`) || !strings.Contains(out, `"collect_logs": false`) {
		t.Fatalf("status %d, out %q", status, out)
	}
}

// TestR018GatewayRenderRefusesABadConfig: a file with a problem renders
// nothing and names the problem.
func TestR018GatewayRenderRefusesABadConfig(t *testing.T) {
	good := `allowed_models: ["workers-ai/@cf/openai/gpt-oss-120b"]`
	if !strings.Contains(repoModels(t), good) {
		t.Fatal("the allowed list in models.yaml is not as this test expects")
	}
	bad := strings.Replace(repoModels(t), good, `allowed_models: ["openrouter/google/gemini-2"]`, 1)
	root := platformRoot(t, bad)
	status, out, errs := exec(t, "gateway", "render", "--root", root, "limits", "dev")
	if status != 1 || out != "" || !strings.Contains(errs, "(R-044)") {
		t.Fatalf("status %d, out %q, err %q", status, out, errs)
	}
}

func TestR018GatewayRenderUsage(t *testing.T) {
	for _, args := range [][]string{
		{"gateway", "render"},
		{"gateway", "render", "route"},
		{"gateway", "render", "routes", "dev"},
		{"gateway", "render", "route", "staging"},
		{"gateway", "render", "route", "dev", "extra"},
	} {
		if status, _, _ := exec(t, args...); status != 2 {
			t.Errorf("%v: status %d, want 2", args, status)
		}
	}
}

// TestR044ValidateChecksTheModelConfig proves R-044 and R-045 (first
// criteria) and R-054 (fifth) at `platformctl validate`: the repository's
// file passes; a blocked entry or a missing file fails, naming the file.
func TestR044ValidateChecksTheModelConfig(t *testing.T) {
	root := platformRoot(t, repoModels(t))
	if status, out, errs := exec(t, "validate", "--root", root, "--schema", schemaFile); status != 0 {
		t.Fatalf("the repository's file: status %d, out %q, err %q", status, out, errs)
	}
	bad := strings.Replace(repoModels(t), `fallback: "openrouter/recursive/flint-v1.1:free"`, `fallback: "openrouter/nvidia/nemotron"`, 1)
	root = platformRoot(t, bad)
	status, out, _ := exec(t, "validate", "--root", root, "--schema", schemaFile)
	if status != 1 || !strings.Contains(out, "platform/config/models.yaml: map.fallback:") || !strings.Contains(out, "(R-045)") {
		t.Fatalf("status %d, out %q", status, out)
	}
	// Validating another project only does not read platform's file.
	writeDesc(t, root, "alpha", railway("alpha", ""))
	if status, out, _ := exec(t, "validate", "alpha", "--root", root, "--schema", schemaFile); status != 0 {
		t.Fatalf("alpha only: status %d, out %q", status, out)
	}
	root = platformRoot(t, "")
	status, out, _ = exec(t, "validate", "--root", root, "--schema", schemaFile)
	if status != 1 || !strings.Contains(out, "platform/config/models.yaml: cannot be read") {
		t.Fatalf("missing file: status %d, out %q", status, out)
	}
}
