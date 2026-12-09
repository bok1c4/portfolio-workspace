// Package keyrecord reads and checks the key record (platform/keys/record.yaml)
// and compares it with the key names a host holds (R-006, R-039, R-041).
//
// The rule that shapes the package: it never reads, receives, prints or stores
// a key value. It works with names, identifiers (which providers display and
// which are not secret), providers, environments and dates. Every problem
// message holds nothing but those.
//
// Nothing here reads os.Args, calls a provider or exits the process.
package keyrecord

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"sort"
	"strings"
	"time"

	"github.com/santhosh-tekuri/jsonschema/v6"
	"github.com/santhosh-tekuri/jsonschema/v6/kind"
	"gopkg.in/yaml.v3"
)

// Environments of a key.
const (
	Development = "development"
	Production  = "production"
)

// Problem is one thing wrong with the record or with a host.
type Problem struct {
	// Subject is what the problem is about: a key name, a provider, a
	// service or the record file. Never a value.
	Subject string
	// Message says what is wrong.
	Message string
	// Rule is the requirement the check serves, for example "R-041".
	Rule string
}

// String formats the problem as "<subject>: <message> (<R-NNN>)".
func (p Problem) String() string {
	return fmt.Sprintf("%s: %s (%s)", p.Subject, p.Message, p.Rule)
}

// Key is one entry of the record.
type Key struct {
	Name       string `json:"name"`
	Identifier string `json:"identifier"`
	// ProviderID is the id the provider's own check returns for the key (for a
	// Cloudflare token, 32 lowercase hexadecimal characters). Optional; not
	// secret.
	ProviderID string `json:"provider_id"`
	// HostName is the variable name a host holds the key under, when it is
	// not Name (GRAFANA_OTLP_TOKEN is held inside OTEL_EXPORTER_OTLP_HEADERS;
	// a project's database address is held as DATABASE_URL). Optional.
	HostName        string `json:"host_name"`
	Provider        string `json:"provider"`
	Environment     string `json:"environment"`
	Created         string `json:"created"`
	UsedInDevOrTest bool   `json:"used_in_dev_or_test"`
	Replaced        string `json:"replaced"`
	Note            string `json:"note"`
}

// Active reports whether the key is in use: a key with a replaced date is
// kept as history only.
func (k Key) Active() bool { return k.Replaced == "" }

// OnHost is the name a host holds the key under: HostName, or else Name.
func (k Key) OnHost() string {
	if k.HostName != "" {
		return k.HostName
	}
	return k.Name
}

// Record is a parsed key record. It is only built from a document that passed
// the schema, the date check and the secret tripwire.
type Record struct {
	SchemaVersion           int      `json:"schema_version"`
	ProductionOnlyProviders []string `json:"production_only_providers"`
	// ProductionPendingProviders are providers whose production keys do not
	// exist yet, because nothing of theirs runs in production yet (R-039 as
	// amended by S-11). They have development keys only for that time.
	ProductionPendingProviders []string `json:"production_pending_providers"`
	Keys                       []Key    `json:"keys"`
}

// Schema is the compiled record schema.
type Schema struct {
	compiled *jsonschema.Schema
}

// LoadSchema reads and compiles the schema file at path.
func LoadSchema(path string) (*Schema, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, fmt.Errorf("cannot read the key record schema: %w", err)
	}
	return NewSchema(raw)
}

// NewSchema compiles a JSON Schema document (draft 2020-12).
func NewSchema(doc []byte) (*Schema, error) {
	data, err := jsonschema.UnmarshalJSON(bytes.NewReader(doc))
	if err != nil {
		return nil, fmt.Errorf("the key record schema is not valid JSON: %w", err)
	}
	id := "record.schema.json"
	if m, ok := data.(map[string]any); ok {
		if s, ok := m["$id"].(string); ok && s != "" {
			id = s
		}
	}
	c := jsonschema.NewCompiler()
	if err := c.AddResource(id, data); err != nil {
		return nil, fmt.Errorf("cannot use the key record schema: %w", err)
	}
	compiled, err := c.Compile(id)
	if err != nil {
		return nil, fmt.Errorf("cannot compile the key record schema: %w", err)
	}
	return &Schema{compiled: compiled}, nil
}

// Parse checks the text of a record: the secret tripwire first (R-040), then
// the schema, then the dates. It returns the record when everything passed
// and otherwise the problems. path is only used in the problems. A problem
// never quotes the text it is about, because that text may be a secret.
func (s *Schema) Parse(path string, data []byte) (*Record, []Problem) {
	fail := func(msg, rule string) (*Record, []Problem) {
		return nil, []Problem{{Subject: path, Message: msg, Rule: rule}}
	}
	var doc any
	if err := yaml.Unmarshal(data, &doc); err != nil {
		// A YAML error can quote the offending line, so only say where.
		return fail("record is not valid YAML"+yamlLine(err), "R-041")
	}
	m, ok := doc.(map[string]any)
	if !ok {
		return fail("record is empty or not a mapping", "R-041")
	}
	doc = normalise(m)

	problems := scanSecrets(path, doc.(map[string]any))
	asJSON, err := json.Marshal(doc)
	if err != nil {
		return fail("record cannot be read as data", "R-041")
	}
	instance, err := jsonschema.UnmarshalJSON(bytes.NewReader(asJSON))
	if err != nil {
		return fail("record cannot be read as data", "R-041")
	}
	if err := s.compiled.Validate(instance); err != nil {
		var verr *jsonschema.ValidationError
		if errors.As(err, &verr) {
			return nil, sorted(append(problems, schemaProblems(path, verr)...))
		}
		return nil, sorted(append(problems, Problem{Subject: path, Message: "record failed the schema", Rule: "R-041"}))
	}
	var r Record
	if err := json.Unmarshal(asJSON, &r); err != nil {
		return nil, sorted(append(problems, Problem{Subject: path, Message: "record cannot be read", Rule: "R-041"}))
	}
	for i, k := range r.Keys {
		for field, v := range map[string]string{"created": k.Created, "replaced": k.Replaced} {
			if v != "" {
				if _, err := time.Parse("2006-01-02", v); err != nil {
					problems = append(problems, Problem{Subject: path, Rule: "R-041",
						Message: fmt.Sprintf("keys[%d] `%s` is not a calendar date (YYYY-MM-DD)", i, field)})
				}
			}
		}
	}
	if len(problems) > 0 {
		return nil, sorted(problems)
	}
	return &r, nil
}

// yamlLine returns " near line N" when the YAML error says a line, and
// nothing otherwise.
func yamlLine(err error) string {
	msg := err.Error()
	const p = "yaml: line "
	if i := strings.Index(msg, p); i >= 0 {
		rest := msg[i+len(p):]
		n := 0
		for n < len(rest) && rest[n] >= '0' && rest[n] <= '9' {
			n++
		}
		if n > 0 {
			return " near line " + rest[:n]
		}
	}
	return ""
}

// normalise turns what YAML decodes as a timestamp back into the YYYY-MM-DD
// text the schema expects, and map[any]any into map[string]any.
func normalise(v any) any {
	switch t := v.(type) {
	case map[string]any:
		for k, x := range t {
			t[k] = normalise(x)
		}
		return t
	case []any:
		for i, x := range t {
			t[i] = normalise(x)
		}
		return t
	case time.Time:
		return t.Format("2006-01-02")
	}
	return v
}

func sorted(ps []Problem) []Problem {
	sort.SliceStable(ps, func(i, j int) bool { return ps[i].String() < ps[j].String() })
	return ps
}

// schemaProblems turns the schema's errors into one Problem each, naming the
// field and the rule broken but never the value found there.
func schemaProblems(path string, verr *jsonschema.ValidationError) []Problem {
	var out []Problem
	seen := map[string]bool{}
	add := func(msg string) {
		if !seen[msg] {
			seen[msg] = true
			out = append(out, Problem{Subject: path, Message: msg, Rule: "R-041"})
		}
	}
	for _, u := range verr.BasicOutput().Errors {
		if u.Error == nil {
			continue
		}
		field := strings.TrimPrefix(u.InstanceLocation, "/")
		switch k := u.Error.Kind.(type) {
		case *kind.Group, *kind.Schema, *kind.Reference:
			continue
		case *kind.Required:
			for _, name := range k.Missing {
				add(fmt.Sprintf("required field `%s` is missing", join(field, name)))
			}
		case *kind.AdditionalProperties:
			for _, name := range k.Properties {
				add(fmt.Sprintf("unknown field `%s` is not allowed", join(field, safeName(name))))
			}
		default:
			where := "record"
			if field != "" {
				where = "field `" + field + "`"
			}
			kw := "schema"
			if p := u.KeywordLocation; p != "" {
				kw = p[strings.LastIndex(p, "/")+1:]
			}
			add(fmt.Sprintf("%s does not satisfy the schema (%s)", where, kw))
		}
	}
	if len(out) == 0 {
		add("record does not match the schema")
	}
	return out
}

func join(parent, name string) string {
	if parent == "" {
		return name
	}
	return parent + "/" + name
}

// safeName shows a field name only when it looks like a field name, since a
// mistaken paste could put a secret where a field name goes.
func safeName(n string) string {
	if len(n) <= 40 && !LooksLikeSecret(n) {
		return n
	}
	return "(name withheld)"
}

// Check runs every record check (R-039 and R-041, not the host comparison).
func (r *Record) Check() []Problem {
	return sorted(append(r.CheckProviders(), r.CheckUsage()...))
}

// CheckProviders applies R-039 to the keys in use. A key with a replaced date
// is history and is left out.
func (r *Record) CheckProviders() []Problem {
	var out []Problem
	add := func(subject, msg string) {
		out = append(out, Problem{Subject: subject, Message: msg, Rule: "R-039"})
	}
	prodOnly := map[string]bool{}
	for _, p := range r.ProductionOnlyProviders {
		prodOnly[p] = true
	}
	pending := map[string]bool{}
	for _, p := range r.ProductionPendingProviders {
		pending[p] = true
		if prodOnly[p] {
			add(p, "provider is listed as production-only and as production-pending; it can be one of the two")
		}
	}
	type env struct{ dev, prod bool }
	providers := map[string]*env{}
	type pair struct{ name, env string }
	seen := map[pair]bool{}
	dupReported := map[pair]bool{}
	for _, k := range r.Keys {
		if !k.Active() {
			continue
		}
		e := providers[k.Provider]
		if e == nil {
			e = &env{}
			providers[k.Provider] = e
		}
		if k.Environment == Development {
			e.dev = true
		} else {
			e.prod = true
		}
		p := pair{k.Name, k.Environment}
		if seen[p] && !dupReported[p] {
			dupReported[p] = true
			add(k.Name, fmt.Sprintf("key listed twice under %s", k.Environment))
		}
		seen[p] = true
		if prodOnly[k.Provider] && k.Environment == Development {
			add(k.Name, fmt.Sprintf("provider `%s` is production-only, so it has no development key", k.Provider))
		}
	}
	for name, e := range providers {
		if prodOnly[name] {
			continue
		}
		if !e.dev {
			add(name, "provider has no development key")
		}
		if pending[name] {
			// Its production keys are made later (S-11). Once one is
			// listed the provider is no longer pending, and leaving it on
			// the list would hide a later loss of that key.
			if e.prod {
				add(name, "provider is listed as production-pending but has a production key: take it off the list")
			}
			continue
		}
		if !e.prod {
			add(name, "provider has no production key")
		}
	}
	for name := range pending {
		if providers[name] == nil {
			add(name, "provider is listed as production-pending but has no key at all")
		}
	}
	// One identifier under both environments means one key shared by both.
	// Replaced entries count too: a retired key must not come back in the
	// other environment.
	byID := map[string]map[string][]string{}
	for _, k := range r.Keys {
		if byID[k.Identifier] == nil {
			byID[k.Identifier] = map[string][]string{}
		}
		byID[k.Identifier][k.Environment] = append(byID[k.Identifier][k.Environment], k.Name)
	}
	for _, envs := range byID {
		if len(envs[Development]) > 0 && len(envs[Production]) > 0 {
			names := append(append([]string{}, envs[Development]...), envs[Production]...)
			sort.Strings(names)
			add(names[0], fmt.Sprintf("the same identifier is listed under both development and production (keys: %s)", strings.Join(uniq(names), ", ")))
		}
	}
	return sorted(out)
}

func uniq(s []string) []string {
	var out []string
	for i, x := range s {
		if i == 0 || x != s[i-1] {
			out = append(out, x)
		}
	}
	return out
}

// CheckUsage applies R-041's first criterion: no production key in use is
// marked as used in building or testing.
func (r *Record) CheckUsage() []Problem {
	var out []Problem
	for _, k := range r.Keys {
		if k.Active() && k.Environment == Production && k.UsedInDevOrTest {
			out = append(out, Problem{Subject: k.Name, Rule: "R-041",
				Message: "production key is marked used_in_dev_or_test: replace it before a production deploy"})
		}
	}
	return sorted(out)
}

// Service is a service whose host is compared with the record.
type Service struct {
	// Name is the service as the host knows it (description field `service`).
	Name string
	// Required are the key names its description requires (field `keys`).
	Required []string
}

// ErrServiceNotFound is what a HostNames returns for a service it has no
// information about.
var ErrServiceNotFound = errors.New("service not found on the host")

// HostNames reads which key NAMES a host holds for a service. It must never
// return, keep or log a value.
//
// Extension point (design task T-03): the real Railway and Vercel readers
// implement this interface. What their APIs expose is unconfirmed, so none
// exists yet; the only implementation is the file-backed fake in the command.
type HostNames interface {
	KeyNames(ctx context.Context, service string) ([]string, error)
}

// CheckHost compares each service's host with the description and the record
// (R-006, R-041; OQ-086). A host holds keys and plain settings side by side
// and no host marks which is which, so a name counts as a key when the
// service's description requires it or the record knows it:
//   - a required name missing on the host is R-006;
//   - a required name the record does not list as a production key in use
//     (by its host name) is R-041;
//   - any other name on the host that the record knows as a key name, but not
//     as a production key in use (a development key, a replaced one), is
//     R-041;
//   - any other name is a plain setting and is not reported.
//
// A host that cannot be read is reported, never taken as passing.
func (r *Record) CheckHost(ctx context.Context, host HostNames, services []Service) []Problem {
	inUse := map[string]bool{} // production keys in use, by host name
	known := map[string]bool{} // every name the record gives a key
	for _, k := range r.Keys {
		known[k.Name] = true
		known[k.OnHost()] = true
		if k.Active() && k.Environment == Production {
			inUse[k.OnHost()] = true
		}
	}
	var out []Problem
	for _, s := range services {
		names, err := host.KeyNames(ctx, s.Name)
		if err != nil {
			msg := "cannot read the key names on the host: " + firstLine(err.Error())
			if errors.Is(err, ErrServiceNotFound) {
				msg = "the host source has no such service, so its keys cannot be compared"
			}
			out = append(out, Problem{Subject: s.Name, Message: msg, Rule: "R-006"})
			continue
		}
		onHost := map[string]bool{}
		for _, n := range names {
			onHost[n] = true
		}
		required := map[string]bool{}
		for _, n := range s.Required {
			required[n] = true
			if !onHost[n] {
				out = append(out, Problem{Subject: n, Rule: "R-006",
					Message: fmt.Sprintf("required by service `%s` but missing on the host", s.Name)})
			}
			if !inUse[n] {
				out = append(out, Problem{Subject: n, Rule: "R-041",
					Message: fmt.Sprintf("required by service `%s` but not in the record as a production key in use", s.Name)})
			}
		}
		for n := range onHost {
			if !required[n] && known[n] && !inUse[n] {
				out = append(out, Problem{Subject: n, Rule: "R-041",
					Message: fmt.Sprintf("held by the host for service `%s` but not in the record as a production key in use", s.Name)})
			}
		}
	}
	return sorted(out)
}

func firstLine(s string) string {
	if i := strings.IndexByte(s, '\n'); i >= 0 {
		return s[:i]
	}
	return s
}
