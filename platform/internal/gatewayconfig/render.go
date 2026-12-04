package gatewayconfig

import (
	"bytes"
	"encoding/json"
	"fmt"
	"slices"
	"strconv"
)

// Element ids of the route. Fixed names, so that the same configuration
// always gives the same route and a reader of the dashboard can follow it.
const (
	idStart           = "start"
	idTierFallback    = "tier-is-fallback"
	idTierPrimary     = "tier-is-primary"
	idImage           = "has-image"
	idImageTier       = "image-tier-is-primary"
	idFallbackAllowed = "fallback-allowed"
	idModelFallback   = "model-fallback"
	idModelImage      = "model-image"
	idEnd             = "end"
	idNoModel         = "end-no-model"
)

func idLabel(label string) string { return "label-is-" + label }
func idModel(label string) string { return "model-" + label }

// Element is one node of a dynamic route, in the form Cloudflare's
// documentation gives (json-configuration, read 2026-12-04): an id, a type
// (start, conditional, model, end), its properties and its outputs, each
// output naming the next element.
type Element struct {
	ID         string            `json:"id"`
	Type       string            `json:"type"`
	Properties any               `json:"properties,omitempty"`
	Outputs    map[string]Output `json:"outputs"`
}

// Output points at the next element.
type Output struct {
	ElementID string `json:"elementId"`
}

// ModelProperties are a model node's properties.
type ModelProperties struct {
	Provider string `json:"provider"`
	Model    string `json:"model"`
	Timeout  int    `json:"timeout"`
	Retries  int    `json:"retries"`
}

// ConditionalProperties hold one condition on one metadata key.
type ConditionalProperties struct {
	Conditions map[string]map[string]any `json:"conditions"`
}

// RouteBody is the body of Cloudflare's "create a route" call: the name and
// the elements. A new version takes the elements alone.
type RouteBody struct {
	Name     string    `json:"name"`
	Elements []Element `json:"elements"`
}

func eq(key string, value any) ConditionalProperties {
	return ConditionalProperties{Conditions: map[string]map[string]any{"metadata." + key: {"$eq": value}}}
}

func next(id string) map[string]Output { return map[string]Output{"next": {id}} }

func branch(t, f string) map[string]Output {
	return map[string]Output{"true": {t}, "false": {f}}
}

// BuildRoute builds the route of one environment. The library sends, in the
// `cf-aig-metadata` header, `label`, `tier` (primary or fallback),
// `fallback_allowed` and `image` (models.py, _gateway_request). The route:
//
//	start -> image?             yes: tier is primary?  yes: the image model
//	                                                    no: end with no model
//	      -> tier is fallback?  yes: the fallback model
//	      -> tier is primary?   no: end with no model (unknown or missing tier)
//	      -> label is simple? medium? hard?  each: that label's model
//	         none of them: end with no model (unknown or missing label;
//	         never a default model, R-017)
//	each label's model: success -> end; fallback (refused, failed, timed
//	out) -> fallback allowed? yes: the fallback model; no: end
//	the image model: success -> end; fallback -> end. The fallback model
//	does not read images (OQ-058; map.fallback_reads_images), so a request
//	with an image has no fallback and never reaches it on any path (R-055,
//	R-019; S-9, proposed 2026-12-04). The image condition comes first so
//	that tier fallback cannot take an image there either.
//	the fallback model: success -> end; fallback -> end. Cloudflare requires
//	a fallback output on every model node (seen on 2026-12-04: creating the
//	route without one was refused, HTTP 400 code 7001 "Required"), so the
//	fallback model's leads to the end and no other model is asked.
func BuildRoute(c *Config) RouteBody {
	model := func(id, m string, timeout int, fallback string) Element {
		out := map[string]Output{"success": {idEnd}, "fallback": {fallback}}
		return Element{
			ID:   id,
			Type: "model",
			Properties: ModelProperties{
				Provider: Provider(m),
				Model:    ID(m),
				Timeout:  timeout,
				Retries:  c.Route.Retries,
			},
			Outputs: out,
		}
	}
	primary := c.Route.PrimaryTimeoutMS
	els := []Element{
		{ID: idStart, Type: "start", Outputs: next(idImage)},
		{ID: idImage, Type: "conditional", Properties: eq("image", true), Outputs: branch(idImageTier, idTierFallback)},
		{ID: idImageTier, Type: "conditional", Properties: eq("tier", "primary"), Outputs: branch(idModelImage, idNoModel)},
		{ID: idTierFallback, Type: "conditional", Properties: eq("tier", "fallback"), Outputs: branch(idModelFallback, idTierPrimary)},
		{ID: idTierPrimary, Type: "conditional", Properties: eq("tier", "primary"), Outputs: branch(idLabel(Labels[0]), idNoModel)},
	}
	for i, label := range Labels {
		otherwise := idNoModel
		if i+1 < len(Labels) {
			otherwise = idLabel(Labels[i+1])
		}
		els = append(els, Element{ID: idLabel(label), Type: "conditional", Properties: eq("label", label), Outputs: branch(idModel(label), otherwise)})
	}
	for _, label := range Labels {
		els = append(els, model(idModel(label), c.Map.ForLabel(label), primary, idFallbackAllowed))
	}
	els = append(els,
		// No fallback for an image (S-9): its fallback output is the end.
		model(idModelImage, c.Map.Image, primary, idEnd),
		Element{ID: idFallbackAllowed, Type: "conditional", Properties: eq("fallback_allowed", true), Outputs: branch(idModelFallback, idEnd)},
		model(idModelFallback, c.Map.Fallback, c.Route.FallbackTimeoutMS, idEnd),
		Element{ID: idEnd, Type: "end", Outputs: map[string]Output{}},
		Element{ID: idNoModel, Type: "end", Outputs: map[string]Output{}},
	)
	return RouteBody{Name: c.Route.Name, Elements: els}
}

// RenderRoute returns the route as indented JSON ending in a newline.
// encoding/json writes struct fields in declaration order and map keys
// sorted, so the bytes depend on the configuration alone.
func RenderRoute(c *Config) ([]byte, error) {
	return marshal(BuildRoute(c))
}

// Limits returns the body of the Worker's `limits` call for an environment
// (store/worker/src/calls.ts, `limits`; store/examples/limits.json): the
// shares, the per-visitor limits, the model each label, image request and
// embedding is reserved at, a rate in and out for every Workers AI model the
// store may reserve at, and the quota codes.
func Limits(c *Config, env string) (map[string]any, error) {
	if !slices.Contains(Environments, env) {
		return nil, fmt.Errorf("unknown environment %q (dev or prod)", env)
	}
	share := c.Shares[env]
	l := map[string]any{
		"share.workers-ai":           share.WorkersAI,
		"share.openrouter":           share.OpenRouter,
		"visitor.limit":              c.Visitor.QuestionsPerDay,
		"visitor.calls_per_question": c.Visitor.CallsPerQuestion,
		"model.simple":               c.Map.Simple,
		"model.medium":               c.Map.Medium,
		"model.hard":                 c.Map.Hard,
		"model.image":                c.Map.Image,
		"model.embed":                c.Map.Embedding,
		"quota_codes":                c.QuotaCodes,
	}
	for _, m := range rated(c) {
		r := c.Rates[m]
		l["rate_in."+m] = number(r.In)
		l["rate_out."+m] = number(r.Out)
	}
	return map[string]any{"limits": l}, nil
}

// number writes a whole rate as an integer, so 1542 is not written 1542.0
// or 1.542e+03.
func number(f float64) json.Number {
	if f == float64(int64(f)) {
		return json.Number(strconv.FormatInt(int64(f), 10))
	}
	return json.Number(strconv.FormatFloat(f, 'f', -1, 64))
}

// RenderLimits returns the `limits` body as indented JSON ending in a newline.
func RenderLimits(c *Config, env string) ([]byte, error) {
	l, err := Limits(c, env)
	if err != nil {
		return nil, err
	}
	return marshal(l)
}

// GatewaySettings says which gateway an environment uses and what its
// settings must read back as (R-043, R-046). The apply step compares the
// gateway's `authentication` and `collect_logs` with `expect`.
type GatewaySettings struct {
	Gateway string          `json:"gateway"`
	Expect  map[string]bool `json:"expect"`
}

// ExpectedGateway returns the gateway settings to check for an environment.
func ExpectedGateway(c *Config, env string) (GatewaySettings, error) {
	g, ok := c.Gateways[env]
	if !ok {
		return GatewaySettings{}, fmt.Errorf("no gateway for environment %q", env)
	}
	expect := map[string]bool{}
	if g.RequireAuthentication {
		expect["authentication"] = true
	}
	if g.RequireLogsOff {
		expect["collect_logs"] = false
	}
	return GatewaySettings{Gateway: g.Name, Expect: expect}, nil
}

// RenderGateway returns the gateway settings as indented JSON.
func RenderGateway(c *Config, env string) ([]byte, error) {
	g, err := ExpectedGateway(c, env)
	if err != nil {
		return nil, err
	}
	return marshal(g)
}

func marshal(v any) ([]byte, error) {
	var buf bytes.Buffer
	enc := json.NewEncoder(&buf)
	enc.SetEscapeHTML(false)
	enc.SetIndent("", "  ")
	if err := enc.Encode(v); err != nil {
		return nil, err
	}
	return buf.Bytes(), nil
}
