package keyrecord

import (
	"context"
	"errors"
	"os"
	"strings"
	"testing"
)

const schemaPath = "../../keys/record.schema.json"
const recordPath = "../../keys/record.yaml"

func loadSchema(t *testing.T) *Schema {
	t.Helper()
	s, err := LoadSchema(schemaPath)
	if err != nil {
		t.Fatal(err)
	}
	return s
}

// keyYAML builds one key entry of a record.
func keyYAML(name, id, provider, env string, used bool, extra string) string {
	u := "false"
	if used {
		u = "true"
	}
	return "  - name: " + name + "\n    identifier: " + id + "\n    provider: " + provider +
		"\n    environment: " + env + "\n    created: 2026-12-01\n    used_in_dev_or_test: " + u + "\n" + extra
}

func recordYAML(prodOnly string, keys ...string) string {
	out := "schema_version: 1\nproduction_only_providers: " + prodOnly + "\n"
	if len(keys) == 0 {
		return out + "keys: []\n"
	}
	return out + "keys:\n" + strings.Join(keys, "")
}

func parse(t *testing.T, doc string) (*Record, []Problem) {
	t.Helper()
	return loadSchema(t).Parse("record.yaml", []byte(doc))
}

func mustParse(t *testing.T, doc string) *Record {
	t.Helper()
	r, ps := parse(t, doc)
	if len(ps) > 0 || r == nil {
		t.Fatalf("record should parse, got %v", ps)
	}
	return r
}

func joined(ps []Problem) string {
	var b strings.Builder
	for _, p := range ps {
		b.WriteString(p.String() + "\n")
	}
	return b.String()
}

// TestR039CommittedRecordPasses proves R-039 and R-041 for the committed
// record: it is valid, every check passes, and it lists the keys that exist.
func TestR039CommittedRecordPasses(t *testing.T) {
	raw, err := os.ReadFile(recordPath)
	if err != nil {
		t.Fatal(err)
	}
	r, ps := loadSchema(t).Parse("platform/keys/record.yaml", raw)
	if len(ps) > 0 {
		t.Fatalf("committed record has problems: %s", joined(ps))
	}
	if all := r.Check(); len(all) > 0 {
		t.Fatalf("committed record fails its checks: %s", joined(all))
	}
	// The keys were created on 2026-12-03, five for development and seven for
	// production (the hosts have no development key); the development count
	// store secret was added on 2026-12-04.
	var dev, prod int
	for _, k := range r.Keys {
		switch k.Environment {
		case "development":
			dev++
		case "production":
			prod++
		}
	}
	// 9 development keys since 2026-12-06: the two database addresses of
	// ask-boris on Neon and Neon's API key, whose production keys are made
	// at go-live (S-11). 8 production keys since 2026-12-07: the site's
	// VERCEL_TOKEN, kept in the site's own repository (site P-015). 15 since
	// the go-live rotation of 2026-12-08: the seven old ones kept as
	// replaced history, six new ones and the first production
	// COUNT_STORE_SECRET; CLOUDFLARE_D1_TOKEN has no successor. 19 since
	// 2026-12-09: ask-boris's two production database addresses, and new
	// Grafana write and count store values so Railway could hold the same
	// ones (the old two kept as replaced history). With those addresses Neon
	// has production keys and leaves the pending list. 10 development keys
	// since 2026-12-10: the stage 2 cluster's own Grafana write token,
	// GRAFANA_OTLP_AUTHORIZATION, held only as a sealed secret.
	if dev != 10 || prod != 19 {
		t.Errorf("committed record lists %d development and %d production keys, want 10 and 19", dev, prod)
	}
	if len(r.ProductionPendingProviders) != 0 {
		t.Errorf("production_pending_providers = %v, want none", r.ProductionPendingProviders)
	}
	if strings.Join(r.ProductionOnlyProviders, ",") != "railway,vercel" {
		t.Errorf("production_only_providers = %v", r.ProductionOnlyProviders)
	}
}

// TestR039ProviderNeedsBothEnvironments: a provider with only one set fails,
// naming the provider.
func TestR039ProviderNeedsBothEnvironments(t *testing.T) {
	r := mustParse(t, recordYAML("[]", keyYAML("CF_TOKEN", "id-1", "cloudflare", "production", false, "")))
	ps := r.CheckProviders()
	if len(ps) != 1 || !strings.Contains(ps[0].String(), "cloudflare") ||
		!strings.Contains(ps[0].String(), "development") || !strings.HasSuffix(ps[0].String(), "(R-039)") {
		t.Fatalf("want one R-039 problem about a missing development key, got %v", ps)
	}
	r = mustParse(t, recordYAML("[]", keyYAML("CF_TOKEN", "id-1", "cloudflare", "development", false, "")))
	ps = r.CheckProviders()
	if len(ps) != 1 || !strings.Contains(ps[0].String(), "production") {
		t.Fatalf("want one problem about a missing production key, got %v", ps)
	}
}

// TestR039BothEnvironmentsPass: a provider with both sets passes.
func TestR039BothEnvironmentsPass(t *testing.T) {
	r := mustParse(t, recordYAML("[]",
		keyYAML("CF_TOKEN", "id-1", "cloudflare", "development", true, ""),
		keyYAML("CF_TOKEN", "id-2", "cloudflare", "production", false, "")))
	if ps := r.Check(); len(ps) > 0 {
		t.Fatalf("want no problems, got %s", joined(ps))
	}
}

// TestR039ProductionOnlyProviderIsExempt: a host named in
// production_only_providers needs no development key; giving it one is wrong.
func TestR039ProductionOnlyProviderIsExempt(t *testing.T) {
	r := mustParse(t, recordYAML("[railway, vercel]",
		keyYAML("RAILWAY_API_TOKEN", "id-1", "railway", "production", false, "")))
	if ps := r.Check(); len(ps) > 0 {
		t.Fatalf("production-only provider must be exempt, got %s", joined(ps))
	}
	r = mustParse(t, recordYAML("[railway]",
		keyYAML("RAILWAY_API_TOKEN", "id-1", "railway", "production", false, ""),
		keyYAML("RAILWAY_DEV", "id-2", "railway", "development", false, "")))
	ps := r.CheckProviders()
	if len(ps) != 1 || !strings.Contains(ps[0].String(), "production-only") {
		t.Fatalf("a development key for a production-only provider must fail, got %v", ps)
	}
}

// TestR039ProductionPendingProvider proves R-039 as amended by S-11: a
// provider whose production keys do not exist yet passes with development
// keys only when the record names it as pending; it must then have no
// production key, must have some key, and cannot also be production-only.
func TestR039ProductionPendingProvider(t *testing.T) {
	pendingRecord := func(pending string, keys ...string) string {
		return strings.Replace(recordYAML("[railway]", keys...),
			"keys:", "production_pending_providers: "+pending+"\nkeys:", 1)
	}
	dev := keyYAML("DB_URL_DEV", "id-1", "neon", "development", true, "")
	prod := keyYAML("DB_URL_PROD", "id-2", "neon", "production", false, "")

	r := mustParse(t, pendingRecord("[neon]", dev))
	if ps := r.Check(); len(ps) > 0 {
		t.Fatalf("a pending provider with development keys only must pass, got %s", joined(ps))
	}
	r = mustParse(t, pendingRecord("[]", dev))
	if ps := r.CheckProviders(); len(ps) != 1 || !strings.Contains(ps[0].String(), "no production key") {
		t.Fatalf("without the list the missing production key must fail, got %v", ps)
	}
	r = mustParse(t, pendingRecord("[neon]", dev, prod))
	if ps := r.CheckProviders(); len(ps) != 1 || !strings.Contains(ps[0].String(), "take it off the list") {
		t.Fatalf("a pending provider with a production key must fail, got %v", ps)
	}
	r = mustParse(t, pendingRecord("[neon]", prod))
	if ps := joined(r.CheckProviders()); !strings.Contains(ps, "no development key") {
		t.Fatalf("a pending provider still needs a development key, got %s", ps)
	}
	r = mustParse(t, pendingRecord("[neon]"))
	if ps := r.CheckProviders(); len(ps) != 1 || !strings.Contains(ps[0].String(), "no key at all") {
		t.Fatalf("a pending provider with no key must fail, got %v", ps)
	}
	r = mustParse(t, pendingRecord("[railway]", keyYAML("RAILWAY_API_TOKEN", "id-3", "railway", "production", false, "")))
	if ps := joined(r.CheckProviders()); !strings.Contains(ps, "one of the two") {
		t.Fatalf("a provider on both lists must fail, got %s", ps)
	}
}

// TestR041PendingProvidersKeyBlocksAProductionDeploy proves the second half
// of S-11: a service that needs a key of a pending provider cannot be
// deployed to production. If the host lacks the name it is R-006; if the
// host has it, the record lists no production key of that name, so R-041.
func TestR041PendingProvidersKeyBlocksAProductionDeploy(t *testing.T) {
	doc := strings.Replace(recordYAML("[]",
		keyYAML("CF_TOKEN", "id-1", "cloudflare", "development", true, ""),
		keyYAML("CF_TOKEN", "id-2", "cloudflare", "production", false, ""),
		keyYAML("DB_URL_DEV", "id-3", "neon", "development", true, "")),
		"keys:", "production_pending_providers: [neon]\nkeys:", 1)
	r := mustParse(t, doc)
	svc := []Service{{Name: "api", Required: []string{"CF_TOKEN", "DATABASE_URL"}}}
	ps := joined(r.CheckHost(context.Background(), fakeHost{"api": {"CF_TOKEN"}}, svc))
	if !strings.Contains(ps, "DATABASE_URL") || !strings.Contains(ps, "R-006") {
		t.Fatalf("a missing database key must block (R-006), got %s", ps)
	}
	ps = joined(r.CheckHost(context.Background(), fakeHost{"api": {"CF_TOKEN", "DATABASE_URL"}}, svc))
	if !strings.Contains(ps, "DATABASE_URL") || !strings.Contains(ps, "R-041") {
		t.Fatalf("a database key the record does not list for production must block (R-041), got %s", ps)
	}
}

// TestR039SameIdentifierInBothEnvironmentsFails: one key listed under both.
func TestR039SameIdentifierInBothEnvironmentsFails(t *testing.T) {
	r := mustParse(t, recordYAML("[]",
		keyYAML("CF_TOKEN", "same-id", "cloudflare", "development", false, ""),
		keyYAML("CF_TOKEN", "same-id", "cloudflare", "production", false, "")))
	ps := r.Check()
	if len(ps) != 1 || !strings.Contains(ps[0].String(), "CF_TOKEN") || !strings.HasSuffix(ps[0].String(), "(R-039)") {
		t.Fatalf("want one R-039 problem naming the key, got %v", ps)
	}
	if strings.Contains(joined(ps), "same-id") {
		t.Errorf("message must name keys, not repeat identifiers: %s", joined(ps))
	}
}

// TestR039DuplicateNameInEnvironmentFails: a (name, environment) pair twice;
// a replaced key (it has a replaced date) does not count.
func TestR039DuplicateNameInEnvironmentFails(t *testing.T) {
	r := mustParse(t, recordYAML("[railway]",
		keyYAML("A_TOKEN", "id-1", "railway", "production", false, ""),
		keyYAML("A_TOKEN", "id-2", "railway", "production", false, "")))
	ps := r.CheckProviders()
	if len(ps) != 1 || !strings.Contains(ps[0].String(), "A_TOKEN") || !strings.Contains(ps[0].String(), "twice") {
		t.Fatalf("want one duplicate problem, got %v", ps)
	}
	r = mustParse(t, recordYAML("[railway]",
		keyYAML("A_TOKEN", "id-1", "railway", "production", false, "    replaced: 2026-12-02\n"),
		keyYAML("A_TOKEN", "id-2", "railway", "production", false, "")))
	if ps := r.Check(); len(ps) > 0 {
		t.Fatalf("a replaced key is not a duplicate, got %s", joined(ps))
	}
}

// TestR041ProductionKeyUsedInTestingFails proves R-041's first criterion.
func TestR041ProductionKeyUsedInTestingFails(t *testing.T) {
	r := mustParse(t, recordYAML("[railway]", keyYAML("RAILWAY_API_TOKEN", "id-1", "railway", "production", true, "")))
	ps := r.CheckUsage()
	if len(ps) != 1 || !strings.HasPrefix(ps[0].String(), "RAILWAY_API_TOKEN: ") || !strings.HasSuffix(ps[0].String(), "(R-041)") {
		t.Fatalf("want one R-041 problem naming the key, got %v", ps)
	}
	// A development key may be used in testing.
	r = mustParse(t, recordYAML("[]", keyYAML("K", "id-1", "p", "development", true, "")))
	if ps := r.CheckUsage(); len(ps) > 0 {
		t.Fatalf("development use is allowed, got %v", ps)
	}
}

type fakeHost map[string][]string

func (f fakeHost) KeyNames(_ context.Context, service string) ([]string, error) {
	n, ok := f[service]
	if !ok {
		return nil, ErrServiceNotFound
	}
	return n, nil
}

// TestR006RequiredKeyMissingOnHostIsNamed proves R-006's second criterion:
// the missing name is reported, and no value is involved.
func TestR006RequiredKeyMissingOnHostIsNamed(t *testing.T) {
	r := mustParse(t, recordYAML("[railway]",
		keyYAML("A_TOKEN", "id-1", "railway", "production", false, ""),
		keyYAML("B_TOKEN", "id-2", "railway", "production", false, "")))
	svc := []Service{{Name: "svc", Required: []string{"A_TOKEN", "B_TOKEN"}}}
	ps := r.CheckHost(context.Background(), fakeHost{"svc": {"A_TOKEN"}}, svc)
	if len(ps) != 1 || !strings.HasPrefix(ps[0].String(), "B_TOKEN: ") ||
		!strings.Contains(ps[0].String(), "svc") || !strings.HasSuffix(ps[0].String(), "(R-006)") {
		t.Fatalf("want B_TOKEN reported missing on host svc, got %v", ps)
	}
}

// TestR041HostKeyMissingFromRecordFails proves R-041's second criterion as
// read in OQ-086: a required key the record does not list as a production
// key in use fails, and so does a name the record knows only as a
// development or replaced key; a name the record does not know at all is a
// plain setting (a host holds both side by side) and is not reported.
func TestR041HostKeyMissingFromRecordFails(t *testing.T) {
	r := mustParse(t, recordYAML("[railway]", keyYAML("A_TOKEN", "id-1", "railway", "production", false, "")))
	svc := []Service{{Name: "svc", Required: []string{"A_TOKEN", "B_TOKEN"}}}
	ps := r.CheckHost(context.Background(), fakeHost{"svc": {"A_TOKEN", "B_TOKEN", "PLAIN_SETTING"}}, svc)
	if len(ps) != 1 || !strings.HasPrefix(ps[0].String(), "B_TOKEN: ") || !strings.HasSuffix(ps[0].String(), "(R-041)") {
		t.Fatalf("want only B_TOKEN reported missing from the record, got %v", ps)
	}
	// A development-only name on the host is not a recorded production key.
	r = mustParse(t, recordYAML("[]", keyYAML("D_KEY", "id-1", "p", "development", false, ""),
		keyYAML("D_KEY2", "id-2", "p", "production", false, "")))
	ps = r.CheckHost(context.Background(), fakeHost{"svc": {"D_KEY"}}, []Service{{Name: "svc"}})
	if len(ps) != 1 || !strings.Contains(ps[0].String(), "D_KEY") || !strings.HasSuffix(ps[0].String(), "(R-041)") {
		t.Fatalf("a development key on a production host must be reported, got %v", ps)
	}
}

// TestR041HostNameMapsARecordedKeyToItsVariable proves OQ-086's host_name: a
// key held under another variable name (the Grafana write token inside
// OTEL_EXPORTER_OTLP_HEADERS) passes when the record says so, and a replaced
// key's host name is not a key in use.
func TestR041HostNameMapsARecordedKeyToItsVariable(t *testing.T) {
	doc := recordYAML("[]",
		keyYAML("GRAFANA_OTLP_TOKEN", "otlp-dev", "grafana", "development", true, ""),
		keyYAML("GRAFANA_OTLP_TOKEN", "otlp-prod", "grafana", "production", false, "    host_name: OTEL_EXPORTER_OTLP_HEADERS\n"))
	r := mustParse(t, doc)
	svc := []Service{{Name: "api", Required: []string{"OTEL_EXPORTER_OTLP_HEADERS"}}}
	if ps := r.CheckHost(context.Background(), fakeHost{"api": {"OTEL_EXPORTER_OTLP_HEADERS", "PLATFORM_ENVIRONMENT"}}, svc); len(ps) != 0 {
		t.Fatalf("a key held under its host name must pass, got %v", ps)
	}
	// The record's own name on the host is the development key's name, not a
	// production key in use under that name.
	ps := r.CheckHost(context.Background(), fakeHost{"api": {"OTEL_EXPORTER_OTLP_HEADERS", "GRAFANA_OTLP_TOKEN"}}, svc)
	if len(ps) != 1 || !strings.HasPrefix(ps[0].String(), "GRAFANA_OTLP_TOKEN: ") || !strings.HasSuffix(ps[0].String(), "(R-041)") {
		t.Fatalf("got %v", ps)
	}
	if r.Keys[1].OnHost() != "OTEL_EXPORTER_OTLP_HEADERS" || r.Keys[0].OnHost() != "GRAFANA_OTLP_TOKEN" {
		t.Errorf("OnHost: %q, %q", r.Keys[0].OnHost(), r.Keys[1].OnHost())
	}
}

// TestR006UnknownServiceOnHostIsAProblem: the host source has no such service.
func TestR006UnknownServiceOnHostIsAProblem(t *testing.T) {
	r := mustParse(t, recordYAML("[]"))
	ps := r.CheckHost(context.Background(), fakeHost{}, []Service{{Name: "ghost", Required: []string{"X"}}})
	if len(ps) != 1 || !strings.HasPrefix(ps[0].String(), "ghost: ") || !strings.HasSuffix(ps[0].String(), "(R-006)") {
		t.Fatalf("got %v", ps)
	}
}

type failingHost struct{}

func (failingHost) KeyNames(context.Context, string) ([]string, error) {
	return nil, errors.New("boom")
}

// TestR006HostReadErrorIsReturnedNotHidden: a host that cannot be read is a
// problem for that service, never silent success.
func TestR006HostReadErrorIsReturnedNotHidden(t *testing.T) {
	r := mustParse(t, recordYAML("[]"))
	ps := r.CheckHost(context.Background(), failingHost{}, []Service{{Name: "svc"}})
	if len(ps) != 1 || !strings.Contains(ps[0].String(), "cannot read") {
		t.Fatalf("got %v", ps)
	}
}

// TestR040RecordWithSecretLookingValueFails: the tripwire catches identifiers,
// names and notes that look like a secret, and never prints them.
func TestR040RecordWithSecretLookingValueFails(t *testing.T) {
	secrets := map[string]string{
		"openai prefix":     "sk-abcdefghijklmnop",
		"github prefix":     "ghp_abcdefghijklmnop",
		"cloudflare prefix": "cfut_abcdefghijklmnop",
		"grafana prefix":    "glc_abcdefghijklmnop",
		"bearer":            "'Bearer abcdefghijkl'",
		"high entropy":      "aB3xK9mQ2vL8nR5tY7wZ1cD4fG6hJ0pS",
	}
	for label, v := range secrets {
		for _, field := range []string{"identifier", "note"} {
			extra, id := "", "id-1"
			if field == "identifier" {
				id = v
			} else {
				extra = "    note: " + v + "\n"
			}
			doc := recordYAML("[]", keyYAML("K", id, "p", "development", false, extra))
			_, ps := parse(t, doc)
			if len(ps) == 0 {
				t.Errorf("%s in %s: not caught", label, field)
				continue
			}
			out := joined(ps)
			if !strings.Contains(out, "(R-040)") || strings.Contains(out, strings.Trim(v, "'")) {
				t.Errorf("%s in %s: want an R-040 problem without the value, got %q", label, field, out)
			}
		}
	}
	// A name that looks like a secret is caught too.
	_, ps := parse(t, recordYAML("[]", keyYAML("GHP_ABCDEFGHIJKLMNOP", "id", "p", "development", false, "")))
	_, ps2 := parse(t, recordYAML("[]", keyYAML("ghp_abcdefghijklmnop", "id", "p", "development", false, "")))
	if !strings.Contains(joined(ps2), "(R-040)") || strings.Contains(joined(ps2), "ghp_abcdefghijklmnop") {
		t.Errorf("name: got %q", joined(ps2))
	}
	_ = ps
}

// TestR040OrdinaryIdentifiersAreNotFlagged: a UUID, a 32-hex token id, a
// short word and a sentence in a note are fine.
func TestR040OrdinaryIdentifiersAreNotFlagged(t *testing.T) {
	for _, v := range []string{"3f2504e0-4f89-41d3-9a0c-0305e82c3301", "0123456789abcdef0123456789abcdef", "my-key-1"} {
		doc := recordYAML("[]", keyYAML("K", v, "p", "development", false, "    note: created by hand in the dashboard, rotate yearly\n"))
		if _, ps := parse(t, doc); len(ps) > 0 {
			t.Errorf("%q flagged: %s", v, joined(ps))
		}
	}
}

// TestR041RecordShapeIsChecked: unknown fields, a bad environment, a lower
// case name, a missing field and a bad date are refused by the schema.
func TestR041RecordShapeIsChecked(t *testing.T) {
	bad := map[string]string{
		"unknown field": recordYAML("[]", keyYAML("K", "i", "p", "development", false, "    value: x\n")),
		"environment":   recordYAML("[]", keyYAML("K", "i", "p", "staging", false, "")),
		"lower name":    recordYAML("[]", keyYAML("k", "i", "p", "development", false, "")),
		"bad date":      strings.Replace(recordYAML("[]", keyYAML("K", "i", "p", "development", false, "")), "2026-12-01", "01.12.2026", 1),
		"impossible":    strings.Replace(recordYAML("[]", keyYAML("K", "i", "p", "development", false, "")), "2026-12-01", "2026-13-45", 1),
		"no keys field": "schema_version: 1\nproduction_only_providers: []\n",
		"version":       "schema_version: 2\nproduction_only_providers: []\nkeys: []\n",
		"not yaml":      "keys: [",
	}
	for label, doc := range bad {
		r, ps := parse(t, doc)
		if r != nil || len(ps) == 0 {
			t.Errorf("%s: want problems, got %v", label, ps)
		}
		for _, p := range ps {
			if p.Rule == "" {
				t.Errorf("%s: problem without a rule: %v", label, p)
			}
		}
	}
}

// TestR039ProviderIDIsKnownAndChecked: the optional `provider_id` (the id the
// provider's own check returns) is a known field; for a Cloudflare key it must
// be 32 lowercase hexadecimal characters; it is optional, and another
// provider's id has no fixed form.
func TestR039ProviderIDIsKnownAndChecked(t *testing.T) {
	const good = "d64d636d84520dc1b6ce36d646114a22"
	field := func(v string) string { return "    provider_id: \"" + v + "\"\n" }
	r := mustParse(t, recordYAML("[]", keyYAML("CF_TOKEN", "name-1", "cloudflare", "development", false, field(good))))
	if r.Keys[0].ProviderID != good {
		t.Errorf("provider_id = %q, want %q", r.Keys[0].ProviderID, good)
	}
	mustParse(t, recordYAML("[]", keyYAML("CF_TOKEN", "name-1", "cloudflare", "development", false, "")))
	mustParse(t, recordYAML("[]", keyYAML("OR_KEY", "name-2", "openrouter", "development", false, field("Any-Form-1"))))

	for label, v := range map[string]string{
		"name not id": "portfolio-dev-gateway",
		"upper case":  strings.ToUpper(good),
		"too short":   good[:31],
		"too long":    good + "0",
		"not hex":     strings.Replace(good, "d", "g", 1),
		"empty":       "",
		"with space":  " " + good[:31],
	} {
		r, ps := parse(t, recordYAML("[]", keyYAML("CF_TOKEN", "name-1", "cloudflare", "development", false, field(v))))
		if r != nil || len(ps) == 0 {
			t.Errorf("%s: a Cloudflare provider_id of %q should be refused", label, v)
			continue
		}
		if !strings.Contains(joined(ps), "provider_id") || !strings.HasSuffix(strings.TrimSpace(ps[0].String()), "(R-041)") {
			t.Errorf("%s: want a problem naming provider_id, got %s", label, joined(ps))
		}
		if strings.Contains(joined(ps), v) && v != "" {
			t.Errorf("%s: the problem quotes the value: %s", label, joined(ps))
		}
	}
}

// TestR039CommittedRecordHoldsTheGatewayProviderIDs: the id seen in the
// `confirm` run of 2026-12-04 is recorded for the development gateway token,
// and the one read by the production-token-id job on 2026-12-08 for the
// production token made at go-live.
func TestR039CommittedRecordHoldsTheGatewayProviderIDs(t *testing.T) {
	raw, err := os.ReadFile(recordPath)
	if err != nil {
		t.Fatal(err)
	}
	r, ps := loadSchema(t).Parse("platform/keys/record.yaml", raw)
	if len(ps) > 0 {
		t.Fatal(joined(ps))
	}
	got := map[string]string{}
	for _, k := range r.Keys {
		if k.Name == "CLOUDFLARE_GATEWAY_TOKEN" && k.Active() {
			got[k.Environment] = k.ProviderID
		}
	}
	if got[Development] != "d64d636d84520dc1b6ce36d646114a22" || got[Production] != "da4f800d3d64081fdaf700495784cfd3" || len(got) != 2 {
		t.Errorf("gateway token provider ids = %v", got)
	}
}
