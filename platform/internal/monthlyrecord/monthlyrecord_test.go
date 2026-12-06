package monthlyrecord

import (
	"strings"
	"testing"
	"time"
)

func f(v float64) *float64 { return &v }

func manual(t *testing.T, doc string) Manual {
	t.Helper()
	m, ps := ParseManual([]byte(doc))
	if len(ps) > 0 {
		t.Fatalf("manual should parse, got %v", ps)
	}
	return m
}

const goodMonth = `schema_version: 1
months:
  "2026-12":
    railway: {usd: 5.00, usage_usd: 0.40, entered_on: 2027-01-01}
    cloudflare: {usd: 0, usage: "within the free plan", entered_on: 2027-01-01}
    openrouter: {usd: 0, usage: 12, entered_on: 2027-01-01}
`

func has(ps []string, part string) bool {
	for _, p := range ps {
		if strings.Contains(p, part) {
			return true
		}
	}
	return false
}

// TestR030AMonthWithEveryFigureBreaksNothing proves R-030, R-032 to R-034:
// every provider in use measured, Railway's fee the only charge.
func TestR030AMonthWithEveryFigureBreaksNothing(t *testing.T) {
	r := Build("2026-12", []string{"cloudflare", "openrouter", "railway"}, manual(t, goodMonth),
		[]Service{{Name: "probe", BudgetMB: 32, PeakMB: f(9)}})
	if len(r.Problems) > 0 || r.TotalUSD != 5 {
		t.Fatalf("problems %v, total %.2f", r.Problems, r.TotalUSD)
	}
	for _, row := range r.Rows {
		if !strings.HasPrefix(row.Source, "entered by hand on ") || row.USD == nil {
			t.Errorf("row %+v", row)
		}
	}
}

// TestR030AProviderWithoutAFigureIsNotMeasuredNeverZero proves R-030's
// second criterion.
func TestR030AProviderWithoutAFigureIsNotMeasuredNeverZero(t *testing.T) {
	r := Build("2026-12", []string{"cloudflare", "github", "openrouter", "railway"}, manual(t, goodMonth), nil)
	var gh *Row
	for i := range r.Rows {
		if r.Rows[i].Provider == "github" {
			gh = &r.Rows[i]
		}
	}
	if gh == nil || gh.USD != nil || gh.Source != "not measured" {
		t.Fatalf("github row %+v, want not measured with no amount", gh)
	}
	if !has(r.Problems, "github: not measured") || !has(r.Notes, "leaves out 1 provider") {
		t.Fatalf("problems %v, notes %v", r.Problems, r.Notes)
	}
}

// TestR032AndR033ChargesAreReportedWithTheirRule proves R-032, R-033 and
// R-034: a charge by any provider but Railway, a model provider's charge,
// Railway's usage above the credit and a total above 5 USD.
func TestR032AndR033ChargesAreReportedWithTheirRule(t *testing.T) {
	m := manual(t, `schema_version: 1
months:
  "2026-12":
    railway: {usd: 5.00, usage_usd: 6.10, entered_on: 2027-01-01}
    openrouter: {usd: 0.30, entered_on: 2027-01-01}
    grafana: {usd: 1, entered_on: 2027-01-01}
`)
	r := Build("2026-12", nil, m, nil)
	for _, want := range []string{"openrouter charged 0.30 USD; only Railway may charge (R-033)",
		"grafana charged 1.00 USD; only Railway may charge (R-032)",
		"railway: usage 6.10 USD is above the included 5.00 (R-034)",
		"the month's total is 6.30 USD, above 5.00 (R-032)"} {
		if !has(r.Problems, want) {
			t.Errorf("missing %q in %v", want, r.Problems)
		}
	}
	m = manual(t, "schema_version: 1\nmonths:\n  \"2026-12\":\n    railway: {usd: 5, entered_on: 2027-01-01}\n")
	if r := Build("2026-12", nil, m, nil); !has(r.Problems, "usage_usd (R-034)") {
		t.Errorf("Railway without usage_usd must be reported, got %v", r.Problems)
	}
}

// TestR049AServiceOverItsBudgetIsNamed proves R-049: the record names the
// service, its budget and the measured figure.
func TestR049AServiceOverItsBudgetIsNamed(t *testing.T) {
	r := Build("2026-12", nil, Manual{}, []Service{{Name: "probe", BudgetMB: 32, PeakMB: f(40)}, {Name: "api", BudgetMB: 256}})
	if !has(r.Problems, "probe used up to 40 MB, above its budget of 32 MB (R-049)") {
		t.Fatalf("problems %v", r.Problems)
	}
	if !has(r.Notes, "api: highest memory not measured") {
		t.Fatalf("notes %v", r.Notes)
	}
}

// TestR030TheOwnersFileIsChecked: a figure the owner typed wrongly is
// named, not guessed at.
func TestR030TheOwnersFileIsChecked(t *testing.T) {
	_, ps := ParseManual([]byte(`schema_version: 1
months:
  "2026-13":
    Railway: {usd: -1, entered_on: yesterday}
    cloudflare: {usage_usd: 1, entered_on: 2027-01-01}
`))
	for _, want := range []string{`"2026-13" is not a month`, "a provider is a lower-case name", "usd must be given",
		"entered_on must be a date", "usage_usd is Railway's usage"} {
		if !has(ps, want) {
			t.Errorf("missing %q in %v", want, ps)
		}
	}
	if _, ps := ParseManual([]byte("schema_version: 1\nmonths: {}\nextra: 1\n")); len(ps) == 0 {
		t.Error("an unknown field must be refused")
	}
}

func TestR030PreviousMonth(t *testing.T) {
	if got := PreviousMonth(time.Date(2027, 1, 1, 1, 30, 0, 0, time.UTC)); got != "2026-12" {
		t.Fatalf("got %s", got)
	}
}
