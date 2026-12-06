package gatewayconfig

import (
	"bytes"
	"encoding/json"
	"os"
	"slices"
	"sort"
	"strings"
	"testing"
)

// The repository's own file.
const repoFile = "../../config/models.yaml"

func repoConfig(t *testing.T) *Config {
	t.Helper()
	c, err := Load(repoFile)
	if err != nil {
		t.Fatal(err)
	}
	return c
}

func repoBytes(t *testing.T) []byte {
	t.Helper()
	raw, err := os.ReadFile(repoFile)
	if err != nil {
		t.Fatal(err)
	}
	return raw
}

// edit returns the repository's file with one text replaced, failing if the
// text is not there exactly once.
func edit(t *testing.T, old, new string) *Config {
	t.Helper()
	raw := string(repoBytes(t))
	if strings.Count(raw, old) != 1 {
		t.Fatalf("%q is in models.yaml %d times, want 1", old, strings.Count(raw, old))
	}
	c, err := Parse([]byte(strings.Replace(raw, old, new, 1)))
	if err != nil {
		t.Fatal(err)
	}
	return c
}

func hasProblem(ps []Problem, field, rule string) bool {
	for _, p := range ps {
		if strings.HasPrefix(p.Field, field) && p.Rule == rule {
			return true
		}
	}
	return false
}

// TestR018RepositoryConfigHasNoProblem proves R-018: the configuration in
// the repository passes every check.
func TestR018RepositoryConfigHasNoProblem(t *testing.T) {
	if ps := Check(repoConfig(t)); len(ps) != 0 {
		t.Fatalf("problems: %v", ps)
	}
}

// TestR017MapIsD043 proves R-017's first criterion for the starting map: the
// configuration names D-043's models, D-052's fallback and D-028's embedding
// model, with the ids seen on the gateway (OQ-027, T-01).
func TestR017MapIsD043(t *testing.T) {
	m := repoConfig(t).Map
	want := ModelMap{
		Simple:    "workers-ai/@cf/ibm-granite/granite-4.0-h-micro",
		Medium:    "workers-ai/@cf/google/gemma-4-26b-a4b-it",
		Hard:      "workers-ai/@cf/openai/gpt-oss-120b",
		Image:     "workers-ai/@cf/google/gemma-4-26b-a4b-it",
		Fallback:  "openrouter/recursive/flint-v1.1:free",
		Embedding: "workers-ai/@cf/baai/bge-m3",
	}
	if m != want {
		t.Fatalf("map %+v, want %+v", m, want)
	}
}

func TestR018UnknownFieldIsRefused(t *testing.T) {
	raw := strings.Replace(string(repoBytes(t)), "map:\n", "map:\n  extra: \"workers-ai/x\"\n", 1)
	if _, err := Parse([]byte(raw)); err == nil || !strings.Contains(err.Error(), "extra") {
		t.Fatalf("err %v, want the unknown field named", err)
	}
}

// TestR044R045BlockedEntriesAreRefused proves R-044's and R-045's first
// criteria: a Gemini or Google-served model, or a model of a provider that
// trains on prompts, anywhere in the map, the fallback or the allowed list,
// fails the check.
func TestR044R045BlockedEntriesAreRefused(t *testing.T) {
	cases := []struct {
		name, old, new, field, rule string
	}{
		{"gemini in the allowed list", `allowed_models: ["workers-ai/@cf/openai/gpt-oss-120b"]`, `allowed_models: ["openrouter/x/Gemini-Pro"]`, "allowed_models[0]", "R-044"},
		{"google on openrouter as fallback", `fallback: "openrouter/recursive/flint-v1.1:free"`, `fallback: "openrouter/google/gemma-4-31b-it:free"`, "map.fallback", "R-044"},
		{"nvidia as fallback", `fallback: "openrouter/recursive/flint-v1.1:free"`, `fallback: "openrouter/nvidia/nemotron:free"`, "map.fallback", "R-045"},
		{"liquid in the allowed list", `allowed_models: ["workers-ai/@cf/openai/gpt-oss-120b"]`, `allowed_models: ["openrouter/liquid/lfm"]`, "allowed_models[0]", "R-045"},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			ps := Check(edit(t, c.old, c.new))
			if !hasProblem(ps, c.field, c.rule) {
				t.Fatalf("no %s problem on %s: %v", c.rule, c.field, ps)
			}
		})
	}
}

// TestR033OnlyFreeOpenRouterModels proves the owner's rule of 2026-12-04
// (OQ-058 (a)) at the configuration: an OpenRouter model whose id does not
// end in `:free` is refused wherever it is named, so no call can be billed.
// The committed configuration names only free ones.
func TestR033OnlyFreeOpenRouterModels(t *testing.T) {
	if ps := Check(repoConfig(t)); len(ps) != 0 {
		t.Fatalf("the committed configuration has problems: %v", ps)
	}
	if !strings.HasSuffix(repoConfig(t).Map.Fallback, ":free") {
		t.Fatalf("the committed fallback is not a free variant: %s", repoConfig(t).Map.Fallback)
	}
	ps := Check(edit(t, `fallback: "openrouter/recursive/flint-v1.1:free"`, `fallback: "openrouter/recursive/flint-v1.1"`))
	if !hasProblem(ps, "map.fallback", "R-033") {
		t.Fatalf("a billed fallback passed: %v", ps)
	}
	ps = Check(edit(t, `allowed_models: ["workers-ai/@cf/openai/gpt-oss-120b"]`, `allowed_models: ["openrouter/particle-ai/particle-1"]`))
	if !hasProblem(ps, "allowed_models[0]", "R-033") {
		t.Fatalf("a billed model on the allowed list passed: %v", ps)
	}
	ps = Check(edit(t, `allowed_models: ["workers-ai/@cf/openai/gpt-oss-120b"]`, `allowed_models: ["openrouter/particle-ai/particle-1:free"]`))
	if len(ps) != 0 {
		t.Fatalf("a free model on the allowed list was refused: %v", ps)
	}
}

// TestR054AllowedListNeedsAProviderInUse proves R-054's fifth criterion:
// every model on the allowed list is served by a provider in use and not on
// a blocked list; a Workers AI entry also needs a rate.
func TestR054AllowedListNeedsAProviderInUse(t *testing.T) {
	ps := Check(edit(t, `allowed_models: ["workers-ai/@cf/openai/gpt-oss-120b"]`, `allowed_models: ["groq/llama-3"]`))
	if !hasProblem(ps, "allowed_models[0]", "R-054") {
		t.Fatalf("a provider not in use passed: %v", ps)
	}
	ps = Check(edit(t, `allowed_models: ["workers-ai/@cf/openai/gpt-oss-120b"]`, `allowed_models: ["workers-ai/@cf/meta/unrated"]`))
	if !hasProblem(ps, "rates", "R-018") {
		t.Fatalf("a Workers AI entry with no rate passed: %v", ps)
	}
	ps = Check(edit(t, `allowed_models: ["workers-ai/@cf/openai/gpt-oss-120b"]`, `allowed_models: ["openrouter/particle-ai/particle-1:free"]`))
	if len(ps) != 0 {
		t.Fatalf("an OpenRouter entry in use needs no rate: %v", ps)
	}
	ps = Check(edit(t, `allowed_models: ["workers-ai/@cf/openai/gpt-oss-120b"]`, `allowed_models: ["openrouter/a/b", "openrouter/a/b"]`))
	if !hasProblem(ps, "allowed_models[1]", "R-054") {
		t.Fatalf("a repeated entry passed: %v", ps)
	}
}

// TestR043R046GatewaySettingsAreRequired proves that the configuration
// cannot drop the settings R-043 and R-046 need: authentication on both
// gateways, logging off on production.
func TestR043R046GatewaySettingsAreRequired(t *testing.T) {
	ps := Check(edit(t, "require_logs_off: true", "require_logs_off: false"))
	if !hasProblem(ps, "gateways.prod.require_logs_off", "R-046") {
		t.Fatalf("production logging allowed: %v", ps)
	}
	raw := strings.Replace(string(repoBytes(t)), "require_authentication: true", "require_authentication: false", 1)
	c, err := Parse([]byte(raw))
	if err != nil {
		t.Fatal(err)
	}
	if !hasProblem(Check(c), "gateways.dev.require_authentication", "R-043") {
		t.Fatalf("a gateway without authentication passed")
	}
	g, err := ExpectedGateway(repoConfig(t), "prod")
	if err != nil || g.Gateway != "portfolio-prod" || g.Expect["authentication"] != true ||
		g.Expect["collect_logs"] != false || len(g.Expect) != 2 {
		t.Fatalf("prod gateway %+v, %v", g, err)
	}
	g, _ = ExpectedGateway(repoConfig(t), "dev")
	if g.Gateway != "portfolio-dev" || len(g.Expect) != 1 || g.Expect["authentication"] != true {
		t.Fatalf("dev gateway %+v", g)
	}
}

// TestR017RouteNameIsNotByLabel: the route made by hand is never the one
// generated (OQ-027, note of 2026-12-04).
func TestR017RouteNameIsNotByLabel(t *testing.T) {
	if !hasProblem(Check(edit(t, `name: "portfolio"`, `name: "by-label"`)), "route.name", "R-017") {
		t.Fatal("by-label accepted as the route's name")
	}
	if repoConfig(t).Route.Name != "portfolio" {
		t.Fatal("the library asks for dynamic/portfolio (models.py ROUTE_MODEL)")
	}
}

func TestR018NumbersAreChecked(t *testing.T) {
	for _, c := range []struct{ old, new, field, rule string }{
		{"hard_min_tokens: 6000", "hard_min_tokens: 1000", "labels", "R-016"},
		{"default: 1024", "default: 9000", "max_output_tokens", "R-018"},
		{"workers-ai: 6000", "workers-ai: 7000", "shares", "R-036"},
		{"calls_per_question: 6", "calls_per_question: 0", "visitor", "R-022"},
		{"quota_codes: [3036, 3040]", "quota_codes: []", "quota_codes", "R-020"},
		{`embedding: "workers-ai/@cf/baai/bge-m3"`, `embedding: "workers-ai/@cf/baai/bge-large"`, "map.embedding", "R-024"},
		{`simple: "workers-ai/@cf/ibm-granite/granite-4.0-h-micro"`, `simple: "openrouter/particle-ai/particle-1:free"`, "map.simple", "R-019"},
		{"primary_timeout_ms: 25000", "primary_timeout_ms: 50000", "route", "R-020"},
	} {
		if ps := Check(edit(t, c.old, c.new)); !hasProblem(ps, c.field, c.rule) {
			t.Errorf("%s -> %s: no %s problem on %s: %v", c.old, c.new, c.rule, c.field, ps)
		}
	}
}

// ---------------------------------------------------------------------------
// The route.

// walk follows the route for one request's metadata. fail names the model
// nodes (by provider/model) that take their fallback output, as a refused
// or failed provider would. It returns the models asked, in order, and the
// id of the end reached ("" if the route stops at a model with no fallback
// output, which returns that model's error).
func walk(t *testing.T, r RouteBody, metadata map[string]any, fail ...string) (asked []string, end string) {
	t.Helper()
	byID := map[string]Element{}
	for _, e := range r.Elements {
		byID[e.ID] = e
	}
	id := "start"
	for steps := 0; steps < 100; steps++ {
		e, ok := byID[id]
		if !ok {
			t.Fatalf("no element %q", id)
		}
		switch e.Type {
		case "start":
			id = e.Outputs["next"].ElementID
		case "conditional":
			p := e.Properties.(ConditionalProperties)
			if len(p.Conditions) != 1 {
				t.Fatalf("%s: want one condition", e.ID)
			}
			for key, cond := range p.Conditions {
				v, present := metadata[strings.TrimPrefix(key, "metadata.")]
				// Cloudflare: a missing key makes $eq false.
				if present && v == cond["$eq"] {
					id = e.Outputs["true"].ElementID
				} else {
					id = e.Outputs["false"].ElementID
				}
			}
		case "model":
			p := e.Properties.(ModelProperties)
			m := p.Provider + "/" + p.Model
			asked = append(asked, m)
			if !slices.Contains(fail, m) {
				id = e.Outputs["success"].ElementID
				continue
			}
			out, ok := e.Outputs["fallback"]
			if !ok {
				return asked, ""
			}
			id = out.ElementID
		case "end":
			return asked, e.ID
		default:
			t.Fatalf("unknown type %q", e.Type)
		}
	}
	t.Fatal("the route loops")
	return nil, ""
}

func meta(label, tier string, fallbackAllowed, image bool) map[string]any {
	return map[string]any{"label": label, "tier": tier, "fallback_allowed": fallbackAllowed, "image": image}
}

// TestR017EachLabelReachesItsModel proves R-017's first criterion at the
// route: a primary request of each label is answered by the map's model for
// it, and by nothing else.
func TestR017EachLabelReachesItsModel(t *testing.T) {
	c := repoConfig(t)
	r := BuildRoute(c)
	for _, label := range Labels {
		for _, fb := range []bool{true, false} {
			asked, end := walk(t, r, meta(label, "primary", fb, false))
			if !slices.Equal(asked, []string{c.Map.ForLabel(label)}) || end != "end" {
				t.Errorf("%s (fallback_allowed %v): asked %v, ended %q", label, fb, asked, end)
			}
		}
	}
}

// TestR017UnknownLabelReachesNoModel proves R-017's second criterion at the
// route: a missing or unknown label, or a missing or unknown tier, ends with
// no model asked; there is no default model.
func TestR017UnknownLabelReachesNoModel(t *testing.T) {
	r := BuildRoute(repoConfig(t))
	for name, m := range map[string]map[string]any{
		"unknown label":    meta("extreme", "primary", true, false),
		"label as number":  {"label": 1, "tier": "primary", "fallback_allowed": true, "image": false},
		"no label":         {"tier": "primary", "fallback_allowed": true, "image": false},
		"no metadata":      {},
		"unknown tier":     meta("simple", "secondary", true, false),
		"no tier":          {"label": "simple", "fallback_allowed": true, "image": false},
		"image as text":    {"label": "x", "tier": "primary", "image": "true"},
		"tier upper case":  meta("simple", "PRIMARY", true, false),
		"label upper case": meta("SIMPLE", "primary", true, false),
	} {
		if asked, end := walk(t, r, m); len(asked) != 0 || end != "end-no-model" {
			t.Errorf("%s: asked %v, ended %q", name, asked, end)
		}
	}
}

// TestR055ImageGoesToTheImageModel proves R-055's first criterion at the
// route: with an image and tier primary, every label goes to the image
// model and never a label's text model.
func TestR055ImageGoesToTheImageModel(t *testing.T) {
	c := repoConfig(t)
	r := BuildRoute(c)
	for _, label := range Labels {
		for _, fb := range []bool{true, false} {
			asked, end := walk(t, r, meta(label, "primary", fb, true))
			if !slices.Equal(asked, []string{c.Map.Image}) || end != "end" {
				t.Errorf("%s with image (fallback_allowed %v): asked %v, ended %q", label, fb, asked, end)
			}
		}
	}
}

// TestR055R019ImageNeverReachesTheFallback proves R-055's second criterion
// and R-019 as amended by S-9 (approved 2026-12-04) at the route: the
// fallback model does not read images, so a request with an image, of any
// label (known, unknown or missing) and any tier (primary, fallback,
// unknown or missing), whatever fallback_allowed says and whichever models
// refuse, never asks the fallback model. With tier primary only the image
// model is asked, and when it refuses the route ends; with any other tier
// no model is asked.
func TestR055R019ImageNeverReachesTheFallback(t *testing.T) {
	c := repoConfig(t)
	if c.Map.FallbackReadsImages {
		t.Fatal("the configuration says the fallback reads images")
	}
	r := BuildRoute(c)
	every := []string{c.Map.Simple, c.Map.Medium, c.Map.Hard, c.Map.Image, c.Map.Fallback}
	labels := append(slices.Clone(Labels), "extreme", "")
	tiers := []string{"primary", "fallback", "secondary", ""}
	for _, label := range labels {
		for _, tier := range tiers {
			for _, fb := range []bool{true, false} {
				m := meta(label, tier, fb, true)
				if label == "" {
					delete(m, "label")
				}
				if tier == "" {
					delete(m, "tier")
				}
				for _, fail := range [][]string{nil, {c.Map.Image}, every} {
					asked, end := walk(t, r, m, fail...)
					if slices.Contains(asked, c.Map.Fallback) {
						t.Errorf("label %q tier %q fallback_allowed %v failing %v: asked the fallback: %v", label, tier, fb, fail, asked)
					}
					want, wantEnd := []string{c.Map.Image}, "end"
					if tier != "primary" {
						want, wantEnd = nil, "end-no-model"
					}
					if !slices.Equal(asked, want) || end != wantEnd {
						t.Errorf("label %q tier %q fallback_allowed %v failing %v: asked %v, ended %q; want %v, %q", label, tier, fb, fail, asked, end, want, wantEnd)
					}
				}
			}
		}
	}
	// The image model's fallback output is the end itself.
	for _, e := range r.Elements {
		if e.ID == "model-image" && e.Outputs["fallback"].ElementID != "end" {
			t.Errorf("model-image's fallback output leads to %q", e.Outputs["fallback"].ElementID)
		}
	}
}

// TestR055FallbackReadingImagesIsRefused: the configuration cannot say the
// fallback reads images while the route and the count store give images no
// fallback (S-9).
func TestR055FallbackReadingImagesIsRefused(t *testing.T) {
	ps := Check(edit(t, "fallback_reads_images: false", "fallback_reads_images: true"))
	if !hasProblem(ps, "map.fallback_reads_images", "R-055") {
		t.Fatalf("a fallback reading images passed: %v", ps)
	}
}

// TestR019FallbackOnlyWhenAllowed proves R-019 at the route, for requests
// without an image: a label's model that refuses leads to the fallback
// model only when the count store allowed it (fallback_allowed); tier
// fallback goes straight to it; the fallback model's own fallback output
// leads to the end, never to a model (Cloudflare requires the output on
// every model node).
func TestR019FallbackOnlyWhenAllowed(t *testing.T) {
	c := repoConfig(t)
	r := BuildRoute(c)
	for _, label := range Labels {
		primary := c.Map.ForLabel(label)
		asked, end := walk(t, r, meta(label, "primary", true, false), primary)
		if !slices.Equal(asked, []string{primary, c.Map.Fallback}) || end != "end" {
			t.Errorf("%s refused, allowed: asked %v, ended %q", label, asked, end)
		}
		asked, end = walk(t, r, meta(label, "primary", false, false), primary)
		if !slices.Equal(asked, []string{primary}) || end != "end" {
			t.Errorf("%s refused, not allowed: asked %v, ended %q", label, asked, end)
		}
		asked, end = walk(t, r, meta(label, "fallback", false, false))
		if !slices.Equal(asked, []string{c.Map.Fallback}) || end != "end" {
			t.Errorf("%s tier fallback: asked %v, ended %q", label, asked, end)
		}
		asked, end = walk(t, r, meta(label, "fallback", false, false), c.Map.Fallback)
		if !slices.Equal(asked, []string{c.Map.Fallback}) || end != "end" {
			t.Errorf("%s tier fallback refused: asked %v, ended %q", label, asked, end)
		}
	}
}

// TestR017RouteIsWellFormed: one start, every output names an element,
// every element is reachable, ids are unique, and model nodes carry the
// documented properties.
func TestR017RouteIsWellFormed(t *testing.T) {
	r := BuildRoute(repoConfig(t))
	if r.Name != "portfolio" {
		t.Fatalf("name %q", r.Name)
	}
	ids := map[string]bool{}
	starts := 0
	for _, e := range r.Elements {
		if ids[e.ID] {
			t.Fatalf("id %q twice", e.ID)
		}
		ids[e.ID] = true
		if e.Type == "start" {
			starts++
		}
	}
	if starts != 1 {
		t.Fatalf("%d start elements", starts)
	}
	reached := map[string]bool{"start": true}
	for _, e := range r.Elements {
		for name, o := range e.Outputs {
			if !ids[o.ElementID] {
				t.Errorf("%s.%s points at %q, which does not exist", e.ID, name, o.ElementID)
			}
			reached[o.ElementID] = true
		}
		want := map[string][]string{
			"start": {"next"}, "conditional": {"false", "true"}, "end": {},
		}[e.Type]
		got := make([]string, 0)
		for k := range e.Outputs {
			got = append(got, k)
		}
		sort.Strings(got)
		if e.Type == "model" {
			if !slices.Equal(got, []string{"fallback", "success"}) {
				t.Errorf("%s outputs %v", e.ID, got)
			}
			p := e.Properties.(ModelProperties)
			if p.Provider == "" || p.Model == "" || p.Timeout <= 0 || p.Retries < 0 {
				t.Errorf("%s properties %+v", e.ID, p)
			}
		} else if !slices.Equal(got, want) {
			t.Errorf("%s (%s) outputs %v, want %v", e.ID, e.Type, got, want)
		}
	}
	for id := range ids {
		if !reached[id] {
			t.Errorf("element %q is never reached", id)
		}
	}
}

// TestR018RenderIsDeterministic: the same configuration gives the same
// bytes, whatever the order of its keys in the file.
func TestR018RenderIsDeterministic(t *testing.T) {
	c := repoConfig(t)
	a, _ := RenderRoute(c)
	b, _ := RenderRoute(repoConfig(t))
	if !bytes.Equal(a, b) {
		t.Fatal("two renders of the route differ")
	}
	// The same file with the shares' two environments in the other order.
	moved := edit(t, "shares:\n  dev:\n    workers-ai: 4000\n    openrouter: 20\n  prod:\n    workers-ai: 6000\n    openrouter: 30\n",
		"shares:\n  prod:\n    openrouter: 30\n    workers-ai: 6000\n  dev:\n    openrouter: 20\n    workers-ai: 4000\n")
	for _, env := range Environments {
		x, _ := RenderLimits(c, env)
		y, _ := RenderLimits(moved, env)
		if !bytes.Equal(x, y) {
			t.Fatalf("%s limits differ with the keys reordered", env)
		}
	}
	if !json.Valid(a) || a[len(a)-1] != '\n' {
		t.Fatal("the route is not JSON ending in a newline")
	}
}

// TestR018LimitsHoldWhatTheWorkerNeeds proves R-018's second criterion's
// input side: each environment's `limits` body holds exactly the names the
// Worker requires (store/worker/src/calls.ts, `limits`), the shares of
// D-048, the per-visitor limits of S-8, and a rate in and out for every
// model a label, an image or an embedding is reserved at.
func TestR018LimitsHoldWhatTheWorkerNeeds(t *testing.T) {
	c := repoConfig(t)
	shares := map[string][2]int{"dev": {4000, 20}, "prod": {6000, 30}}
	for _, env := range Environments {
		raw, err := RenderLimits(c, env)
		if err != nil {
			t.Fatal(err)
		}
		var body struct {
			Limits map[string]any `json:"limits"`
		}
		if err := json.Unmarshal(raw, &body); err != nil {
			t.Fatal(err)
		}
		l := body.Limits
		if l["share.workers-ai"] != float64(shares[env][0]) || l["share.openrouter"] != float64(shares[env][1]) {
			t.Errorf("%s shares %v %v", env, l["share.workers-ai"], l["share.openrouter"])
		}
		if l["visitor.limit"] != float64(10) || l["visitor.calls_per_question"] != float64(6) {
			t.Errorf("%s visitor %v %v", env, l["visitor.limit"], l["visitor.calls_per_question"])
		}
		want := []string{"share.workers-ai", "share.openrouter", "visitor.limit", "visitor.calls_per_question",
			"model.simple", "model.medium", "model.hard", "model.image", "model.embed", "quota_codes"}
		for _, k := range []string{"model.simple", "model.medium", "model.hard", "model.image", "model.embed"} {
			m, _ := l[k].(string)
			if !strings.HasPrefix(m, "workers-ai/@cf/") {
				t.Errorf("%s %s = %v", env, k, l[k])
			}
			for _, side := range []string{"rate_in.", "rate_out."} {
				if r, _ := l[side+m].(float64); !(r > 0) {
					t.Errorf("%s: no rate %s%s", env, side, m)
				}
				if !slices.Contains(want, side+m) {
					want = append(want, side+m)
				}
			}
		}
		var got []string
		for k := range l {
			got = append(got, k)
		}
		sort.Strings(got)
		sort.Strings(want)
		if !slices.Equal(got, want) {
			t.Errorf("%s names %v, want %v", env, got, want)
		}
		if l["model.image"] != c.Map.Image || l["model.embed"] != c.Map.Embedding {
			t.Errorf("%s image or embed model wrong", env)
		}
	}
	if _, err := RenderLimits(c, "staging"); err == nil {
		t.Fatal("an unknown environment rendered")
	}
}

// TestR018ChangingAModelChangesOnlyItsNode proves R-018's first criterion's
// configuration side: changing one label's model in the file changes that
// model node in the route and the label's entry in the limits, nothing else.
func TestR018ChangingAModelChangesOnlyItsNode(t *testing.T) {
	before := repoConfig(t)
	// The hard label changes, and the model leaves the allowed list too, so
	// that nothing uses its rate any more.
	raw := strings.Replace(string(repoBytes(t)), `hard: "workers-ai/@cf/openai/gpt-oss-120b"`, `hard: "workers-ai/@cf/ibm-granite/granite-4.0-h-micro"`, 1)
	raw = strings.Replace(raw, `allowed_models: ["workers-ai/@cf/openai/gpt-oss-120b"]`, `allowed_models: []`, 1)
	after, err := Parse([]byte(raw))
	if err != nil {
		t.Fatal(err)
	}
	if ps := Check(after); len(ps) == 0 || !hasProblem(ps, "rates.workers-ai/@cf/openai/gpt-oss-120b", "R-018") {
		// The old model's rate is now unused, which the check reports; the
		// route itself still renders from the rest.
		t.Fatalf("problems %v", ps)
	}
	a, b := BuildRoute(before), BuildRoute(after)
	for i := range a.Elements {
		same, _ := json.Marshal(a.Elements[i])
		other, _ := json.Marshal(b.Elements[i])
		if (a.Elements[i].ID == "model-hard") == bytes.Equal(same, other) {
			t.Errorf("element %s: changed %v", a.Elements[i].ID, !bytes.Equal(same, other))
		}
	}
	for _, e := range BuildRoute(after).Elements {
		if e.ID == "model-hard" && e.Properties.(ModelProperties).Model != "@cf/ibm-granite/granite-4.0-h-micro" {
			t.Fatal("model-hard not changed")
		}
	}
}
