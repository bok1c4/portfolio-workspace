// Package gatewayconfig reads platform/config/models.yaml, checks it, and
// renders from it what the `cloudflare-*` jobs apply: the dynamic route of
// each environment's AI Gateway and the body of the count store Worker's
// `limits` call (design, "A model call", "Limits are configuration"; T-16;
// R-016 to R-019, R-024, R-044, R-045, R-046, R-054, R-055).
//
// Rendering is deterministic: the same file gives the same bytes, so the
// apply step can compare what is in force with what was rendered and change
// nothing when they agree.
package gatewayconfig

import (
	"bytes"
	"errors"
	"fmt"
	"io"
	"os"
	"regexp"
	"slices"
	"sort"
	"strings"

	"gopkg.in/yaml.v3"
)

// RelPath is where the file lives, relative to the repository root.
const RelPath = "platform/config/models.yaml"

// Environments, in the short form the deploy script and the Workers use.
var Environments = []string{"dev", "prod"}

// Labels are the three labels of R-016, in order.
var Labels = []string{"simple", "medium", "hard"}

// Config is models.yaml. Unknown fields are refused when it is read.
type Config struct {
	Route           Route                 `yaml:"route"`
	Gateways        map[string]Gateway    `yaml:"gateways"`
	Labels          LabelRules            `yaml:"labels"`
	MaxOutputTokens OutputTokens          `yaml:"max_output_tokens"`
	Map             ModelMap              `yaml:"map"`
	AllowedModels   []string              `yaml:"allowed_models"`
	ProvidersInUse  []string              `yaml:"providers_in_use"`
	Rates           map[string]Rate       `yaml:"rates"`
	Shares          map[string]Share      `yaml:"shares"`
	Visitor         Visitor               `yaml:"visitor"`
	QuotaCodes      []any                 `yaml:"quota_codes"`
	Blocked         map[string]BlockedSet `yaml:"blocked"`
}

type Route struct {
	Name              string `yaml:"name"`
	PrimaryTimeoutMS  int    `yaml:"primary_timeout_ms"`
	FallbackTimeoutMS int    `yaml:"fallback_timeout_ms"`
	Retries           int    `yaml:"retries"`
}

type Gateway struct {
	Name                  string `yaml:"name"`
	RequireAuthentication bool   `yaml:"require_authentication"`
	RequireLogsOff        bool   `yaml:"require_logs_off"`
}

type LabelRules struct {
	HardMinTokens      int `yaml:"hard_min_tokens"`
	HardMinTools       int `yaml:"hard_min_tools"`
	MediumMinTokens    int `yaml:"medium_min_tokens"`
	ImageTokenEstimate int `yaml:"image_token_estimate"`
}

type OutputTokens struct {
	Default int `yaml:"default"`
	Ceiling int `yaml:"ceiling"`
}

type ModelMap struct {
	Simple    string `yaml:"simple"`
	Medium    string `yaml:"medium"`
	Hard      string `yaml:"hard"`
	Image     string `yaml:"image"`
	Fallback  string `yaml:"fallback"`
	Embedding string `yaml:"embedding"`
	// FallbackReadsImages states whether the fallback model reads images.
	// It is false for the configured fallback (OQ-058, 2026-12-04), and the
	// route and the count store give a request with an image no fallback
	// (S-9, proposed). Check refuses true: a fallback that reads images
	// would need the spec changed first, not a configuration line.
	FallbackReadsImages bool `yaml:"fallback_reads_images"`
}

// ForLabel returns the model the map names for a label.
func (m ModelMap) ForLabel(label string) string {
	switch label {
	case "simple":
		return m.Simple
	case "medium":
		return m.Medium
	case "hard":
		return m.Hard
	}
	return ""
}

type Rate struct {
	In  float64 `yaml:"in"`
	Out float64 `yaml:"out"`
}

type Share struct {
	WorkersAI  int `yaml:"workers-ai"`
	OpenRouter int `yaml:"openrouter"`
}

type Visitor struct {
	QuestionsPerDay  int `yaml:"questions_per_day"`
	CallsPerQuestion int `yaml:"calls_per_question"`
}

type BlockedSet struct {
	Prefixes []string `yaml:"prefixes"`
	Contains []string `yaml:"contains"`
}

// Load reads and decodes the file, refusing unknown fields and a second
// document.
func Load(path string) (*Config, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	return Parse(raw)
}

// Parse decodes the file's bytes.
func Parse(raw []byte) (*Config, error) {
	dec := yaml.NewDecoder(bytes.NewReader(raw))
	dec.KnownFields(true)
	var c Config
	if err := dec.Decode(&c); err != nil {
		if errors.Is(err, io.EOF) {
			return nil, errors.New("the file is empty")
		}
		return nil, err
	}
	var extra any
	if err := dec.Decode(&extra); !errors.Is(err, io.EOF) {
		return nil, errors.New("the file holds more than one YAML document")
	}
	return &c, nil
}

// Problem is one thing wrong with the file, naming the field and the
// requirement it breaks.
type Problem struct {
	Field   string
	Message string
	Rule    string
}

func (p Problem) String() string {
	return fmt.Sprintf("%s: %s (%s)", p.Field, p.Message, p.Rule)
}

var (
	routeName   = regexp.MustCompile(`^[a-z][a-z0-9-]{0,62}$`)
	gatewayName = regexp.MustCompile(`^[a-z0-9][a-z0-9-]{0,62}$`)
	// A model is `<provider>/<id>`; the id has no space or control character.
	modelName = regexp.MustCompile(`^[a-z0-9][a-z0-9-]{0,30}/[!-~]{1,190}$`)
)

// Provider returns the provider part of `<provider>/<id>`.
func Provider(model string) string {
	p, _, _ := strings.Cut(model, "/")
	return p
}

// ID returns the id part of `<provider>/<id>`.
func ID(model string) string {
	_, id, _ := strings.Cut(model, "/")
	return id
}

// Check returns every problem in the configuration, sorted, or none.
func Check(c *Config) []Problem {
	var ps []Problem
	add := func(field, rule, format string, a ...any) {
		ps = append(ps, Problem{Field: field, Message: fmt.Sprintf(format, a...), Rule: rule})
	}

	// The route (R-017).
	if !routeName.MatchString(c.Route.Name) {
		add("route.name", "R-017", "%q is not a route name (lower-case letters, digits and -)", c.Route.Name)
	}
	if c.Route.Name == "by-label" {
		add("route.name", "R-017", "by-label is the route made by hand on portfolio-dev and is never changed (OQ-027)")
	}
	if c.Route.PrimaryTimeoutMS < 1000 || c.Route.FallbackTimeoutMS < 1000 {
		add("route", "R-020", "timeouts must be at least 1000 ms")
	}
	if c.Route.PrimaryTimeoutMS+c.Route.FallbackTimeoutMS > 60000 {
		add("route", "R-020", "primary and fallback timeouts add up to more than the library's 60 seconds (OQ-050)")
	}
	if c.Route.Retries < 0 || c.Route.Retries > 5 {
		add("route.retries", "R-020", "must be between 0 and 5")
	}

	// The gateways (R-043, R-046).
	for _, env := range Environments {
		g, ok := c.Gateways[env]
		f := "gateways." + env
		if !ok {
			add(f, "R-015", "missing")
			continue
		}
		if !gatewayName.MatchString(g.Name) {
			add(f+".name", "R-015", "%q is not a gateway name", g.Name)
		}
		if !g.RequireAuthentication {
			add(f+".require_authentication", "R-043", "must be true: a gateway without authentication lets anyone spend the allowance")
		}
	}
	for env := range c.Gateways {
		if !slices.Contains(Environments, env) {
			add("gateways."+env, "R-015", "unknown environment (dev or prod)")
		}
	}
	if g, ok := c.Gateways["prod"]; ok && !g.RequireLogsOff {
		add("gateways.prod.require_logs_off", "R-046", "must be true: production prompt and answer text is not stored")
	}
	if d, p := c.Gateways["dev"], c.Gateways["prod"]; d.Name != "" && d.Name == p.Name {
		add("gateways", "R-039", "dev and prod name the same gateway")
	}

	// Labels and output tokens (R-016; OQ-049).
	l := c.Labels
	if l.MediumMinTokens < 1 || l.HardMinTokens <= l.MediumMinTokens {
		add("labels", "R-016", "need 1 <= medium_min_tokens < hard_min_tokens")
	}
	if l.HardMinTools < 2 {
		add("labels.hard_min_tools", "R-016", "must be at least 2 (one tool is already medium)")
	}
	if l.ImageTokenEstimate < 1 {
		add("labels.image_token_estimate", "R-055", "must be at least 1")
	}
	if c.MaxOutputTokens.Default < 1 || c.MaxOutputTokens.Default > c.MaxOutputTokens.Ceiling {
		add("max_output_tokens", "R-018", "need 1 <= default <= ceiling")
	}

	// Providers in use (D-042).
	if !slices.Equal(c.ProvidersInUse, []string{"workers-ai", "openrouter"}) {
		add("providers_in_use", "R-019", "must be [workers-ai, openrouter] in that order (D-042)")
	}

	// The map (R-017, R-019, R-024, R-055).
	models := map[string]string{
		"map.simple": c.Map.Simple, "map.medium": c.Map.Medium, "map.hard": c.Map.Hard,
		"map.image": c.Map.Image, "map.fallback": c.Map.Fallback, "map.embedding": c.Map.Embedding,
	}
	for i, m := range c.AllowedModels {
		models[fmt.Sprintf("allowed_models[%d]", i)] = m
	}
	for _, f := range sortedKeys(models) {
		m := models[f]
		if !modelName.MatchString(m) {
			add(f, "R-018", "%q is not `<provider>/<id>`", m)
			continue
		}
		if !slices.Contains(c.ProvidersInUse, Provider(m)) {
			add(f, "R-054", "%s is not a provider in use", Provider(m))
		}
		// R-033 (owner, 2026-12-04, OQ-058 (a)): no model call may cost
		// money. On OpenRouter only a free variant costs nothing, and its id
		// ends in `:free`; the same id without the suffix is billed.
		if Provider(m) == "openrouter" && !strings.HasSuffix(m, ":free") {
			add(f, "R-033", "%s is not a free OpenRouter model: its id must end in `:free`", m)
		}
		for _, list := range sortedKeys(c.Blocked) {
			if blocked(c.Blocked[list], m) {
				rule := "R-045"
				if list == "google" {
					rule = "R-044"
				}
				add(f, rule, "%s is on the blocked list %q", m, list)
			}
		}
	}
	for _, f := range []string{"map.simple", "map.medium", "map.hard", "map.image", "map.embedding"} {
		if m := models[f]; m != "" && Provider(m) != "workers-ai" {
			add(f, "R-019", "must be a Workers AI model: Workers AI is the first provider (D-042, D-043)")
		}
	}
	if Provider(c.Map.Fallback) != "openrouter" {
		add("map.fallback", "R-019", "must be an OpenRouter model (D-042, D-052)")
	}
	// R-055, R-019 (S-9, proposed 2026-12-04): a request with an image has
	// no fallback, and the route and the count store are built that way. A
	// fallback marked as reading images contradicts them; changing that is a
	// change to the spec first.
	if c.Map.FallbackReadsImages {
		add("map.fallback_reads_images", "R-055", "must be false: a request with an image has no fallback (S-9); the route never sends one to the fallback")
	}
	if c.Map.Embedding != "workers-ai/@cf/baai/bge-m3" {
		add("map.embedding", "R-024", "must be workers-ai/@cf/baai/bge-m3 (D-028); it is never replaced")
	}
	seen := map[string]bool{}
	for i, m := range c.AllowedModels {
		if seen[m] {
			add(fmt.Sprintf("allowed_models[%d]", i), "R-054", "%s is listed twice", m)
		}
		seen[m] = true
	}

	// Rates: every Workers AI model the store can reserve at (R-018, R-036).
	for _, m := range rated(c) {
		r, ok := c.Rates[m]
		if !ok {
			add("rates", "R-018", "no rate for %s", m)
			continue
		}
		if !(r.In > 0) || !(r.Out > 0) {
			add("rates."+m, "R-018", "in and out must be above 0")
		}
	}
	for _, m := range sortedKeys(c.Rates) {
		if !slices.Contains(rated(c), m) {
			add("rates."+m, "R-018", "a rate for a model nothing uses")
		}
	}

	// Shares (R-023, R-048, R-036; D-048).
	for _, env := range Environments {
		s, ok := c.Shares[env]
		if !ok {
			add("shares."+env, "R-023", "missing")
			continue
		}
		if s.WorkersAI < 0 || s.OpenRouter < 0 {
			add("shares."+env, "R-023", "shares must be at least 0")
		}
	}
	for env := range c.Shares {
		if !slices.Contains(Environments, env) {
			add("shares."+env, "R-023", "unknown environment (dev or prod)")
		}
	}
	if d, p := c.Shares["dev"], c.Shares["prod"]; d.WorkersAI+p.WorkersAI > 10000 || d.OpenRouter+p.OpenRouter > 50 {
		add("shares", "R-036", "the two shares add up to more than the daily allowance (10,000 units, 50 requests)")
	}

	// Visitors (R-022, S-8).
	if c.Visitor.QuestionsPerDay < 0 || c.Visitor.CallsPerQuestion < 1 {
		add("visitor", "R-022", "questions_per_day must be at least 0 and calls_per_question at least 1")
	}

	// Quota codes (R-020).
	if len(c.QuotaCodes) == 0 {
		add("quota_codes", "R-020", "must list at least one code")
	}
	for i, q := range c.QuotaCodes {
		switch v := q.(type) {
		case int:
		case string:
			if v == "" {
				add(fmt.Sprintf("quota_codes[%d]", i), "R-020", "an empty code")
			}
		default:
			add(fmt.Sprintf("quota_codes[%d]", i), "R-020", "a code is a whole number or a text")
		}
	}

	// Blocked lists (R-044, R-045).
	for list, rule := range map[string]string{"train_on_prompts": "R-045", "google": "R-044"} {
		b, ok := c.Blocked[list]
		if !ok || len(b.Prefixes)+len(b.Contains) == 0 {
			add("blocked."+list, rule, "missing or empty")
		}
	}
	for list := range c.Blocked {
		if list != "train_on_prompts" && list != "google" {
			add("blocked."+list, "R-045", "unknown list (train_on_prompts or google)")
		}
	}

	sort.SliceStable(ps, func(i, j int) bool { return ps[i].String() < ps[j].String() })
	return ps
}

func blocked(b BlockedSet, model string) bool {
	low := strings.ToLower(model)
	for _, p := range b.Prefixes {
		if p != "" && strings.HasPrefix(low, strings.ToLower(p)) {
			return true
		}
	}
	for _, s := range b.Contains {
		if s != "" && strings.Contains(low, strings.ToLower(s)) {
			return true
		}
	}
	return false
}

// rated returns, sorted and without repeats, the Workers AI models the
// count store may reserve at and so needs a rate for: the map, the image and
// embedding models, and the Workers AI entries of the allowed list.
func rated(c *Config) []string {
	set := map[string]bool{}
	for _, m := range []string{c.Map.Simple, c.Map.Medium, c.Map.Hard, c.Map.Image, c.Map.Embedding} {
		if Provider(m) == "workers-ai" {
			set[m] = true
		}
	}
	for _, m := range c.AllowedModels {
		if Provider(m) == "workers-ai" {
			set[m] = true
		}
	}
	return sortedKeys(set)
}

func sortedKeys[V any](m map[string]V) []string {
	keys := make([]string, 0, len(m))
	for k := range m {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	return keys
}
