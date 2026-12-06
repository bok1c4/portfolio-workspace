// Package monthlyrecord builds the monthly cost record of R-030 and checks
// it against R-032 to R-034 and R-049 (design, "Monthly record and
// housekeeping"; task T-19).
//
// Where each provider's figure comes from by program is task T-04 and not
// confirmed for any provider, so today every figure is one the owner types
// from the provider's billing page into costs/manual.yaml (D-058), and the
// record marks it as entered by hand. A provider in use with no figure is
// "not measured", never zero (R-030).
package monthlyrecord

import (
	"bytes"
	"fmt"
	"regexp"
	"sort"
	"strings"
	"time"

	"gopkg.in/yaml.v3"
)

// Limits of the specification, in USD a month.
const (
	TotalLimitUSD   = 5.0 // R-032: everything, the Railway plan's fee included
	RailwayUsageUSD = 5.0 // R-034: Railway usage apart from the plan's fee
)

// ModelProviders are the providers that bill model calls (R-033).
var ModelProviders = map[string]bool{"cloudflare": true, "openrouter": true}

// ChargedProvider is the one provider allowed a charge (R-032): Railway's
// plan fee.
const ChargedProvider = "railway"

// Entry is one provider's month as the owner typed it.
type Entry struct {
	USD       *float64 `yaml:"usd"`
	Usage     any      `yaml:"usage"`
	UsageUSD  *float64 `yaml:"usage_usd"` // Railway only: usage apart from the plan's fee (R-034)
	EnteredOn string   `yaml:"entered_on"`
	Note      string   `yaml:"note"`
}

// Manual is costs/manual.yaml.
type Manual struct {
	SchemaVersion int                         `yaml:"schema_version"`
	Months        map[string]map[string]Entry `yaml:"months"`
}

var (
	monthForm = regexp.MustCompile(`^[0-9]{4}-(0[1-9]|1[0-2])$`)
	dayForm   = regexp.MustCompile(`^[0-9]{4}-[0-9]{2}-[0-9]{2}$`)
	nameForm  = regexp.MustCompile(`^[a-z][a-z0-9-]*$`)
)

// ParseManual reads and checks the file. Every problem is named.
func ParseManual(data []byte) (Manual, []string) {
	var m Manual
	dec := yaml.NewDecoder(bytesReader(data))
	dec.KnownFields(true)
	if err := dec.Decode(&m); err != nil {
		return Manual{}, []string{"costs/manual.yaml is not the shape expected: " + firstLine(err.Error())}
	}
	var problems []string
	if m.SchemaVersion != 1 {
		problems = append(problems, "costs/manual.yaml: schema_version must be 1")
	}
	for month, providers := range m.Months {
		if !monthForm.MatchString(month) {
			problems = append(problems, fmt.Sprintf("costs/manual.yaml: %q is not a month written YYYY-MM", month))
		}
		for p, e := range providers {
			where := fmt.Sprintf("costs/manual.yaml: %s %s", month, p)
			if !nameForm.MatchString(p) {
				problems = append(problems, where+": a provider is a lower-case name")
			}
			if e.USD == nil || *e.USD < 0 {
				problems = append(problems, where+": usd must be given, 0 or more")
			}
			if e.UsageUSD != nil && (p != ChargedProvider || *e.UsageUSD < 0) {
				problems = append(problems, where+": usage_usd is Railway's usage in USD, 0 or more, and Railway's only")
			}
			if !dayForm.MatchString(e.EnteredOn) {
				problems = append(problems, where+": entered_on must be a date written YYYY-MM-DD")
			}
		}
	}
	sort.Strings(problems)
	return m, problems
}

// Service is one Railway service's budget and its month's highest measured
// memory, if measured.
type Service struct {
	Name     string
	BudgetMB int
	PeakMB   *float64
}

// Row is one provider's line of the record, as the count store keeps it.
type Row struct {
	Provider string   `json:"provider"`
	USD      *float64 `json:"usd"`
	Usage    any      `json:"usage"`
	Source   string   `json:"source"`
}

// ServiceRow is one service's line, as the count store keeps it.
type ServiceRow struct {
	Service  string   `json:"service"`
	BudgetMB int      `json:"budget_mb"`
	PeakMB   *float64 `json:"peak_mb"`
}

// Record is one month's record and what it breaks.
type Record struct {
	Month    string
	Rows     []Row
	Services []ServiceRow
	TotalUSD float64 // over measured providers only
	Problems []string
	Notes    []string
}

// Build makes the record for month from the providers in use, the manual
// figures and the services.
func Build(month string, inUse []string, manual Manual, services []Service) Record {
	r := Record{Month: month}
	entries := manual.Months[month]
	providers := map[string]bool{}
	for _, p := range inUse {
		providers[p] = true
	}
	for p := range entries {
		providers[p] = true
	}
	var names []string
	for p := range providers {
		names = append(names, p)
	}
	sort.Strings(names)
	unmeasured := 0
	for _, p := range names {
		e, ok := entries[p]
		if !ok || e.USD == nil {
			unmeasured++
			r.Rows = append(r.Rows, Row{Provider: p, Source: "not measured"})
			r.Problems = append(r.Problems, fmt.Sprintf("%s: not measured for %s; type it into costs/manual.yaml (R-030)", p, month))
			continue
		}
		// The store keeps a number, a text of at most 200 characters or
		// nothing; Railway's usage is its usage in USD (R-034).
		var usage any
		switch u := e.Usage.(type) {
		case int:
			usage = float64(u)
		case float64:
			usage = u
		case string:
			if len(u) > 200 {
				u = u[:200]
			}
			usage = u
		}
		if p == ChargedProvider && e.UsageUSD != nil {
			usage = *e.UsageUSD
		}
		r.Rows = append(r.Rows, Row{Provider: p, USD: e.USD, Usage: usage, Source: "entered by hand on " + e.EnteredOn})
		r.TotalUSD += *e.USD
		if p != ChargedProvider && *e.USD > 0 {
			rule := "R-032"
			if ModelProviders[p] {
				rule = "R-033"
			}
			r.Problems = append(r.Problems, fmt.Sprintf("%s charged %.2f USD; only Railway may charge (%s)", p, *e.USD, rule))
		}
		if p == ChargedProvider {
			switch {
			case e.UsageUSD == nil:
				r.Problems = append(r.Problems, "railway: its usage apart from the plan's fee is not measured; give usage_usd (R-034)")
			case *e.UsageUSD > RailwayUsageUSD:
				r.Problems = append(r.Problems, fmt.Sprintf("railway: usage %.2f USD is above the included %.2f (R-034)", *e.UsageUSD, RailwayUsageUSD))
			}
		}
	}
	if r.TotalUSD > TotalLimitUSD {
		r.Problems = append(r.Problems, fmt.Sprintf("the month's total is %.2f USD, above %.2f (R-032)", r.TotalUSD, TotalLimitUSD))
	}
	if unmeasured > 0 {
		r.Notes = append(r.Notes, fmt.Sprintf("the total %.2f USD leaves out %d provider(s) not measured", r.TotalUSD, unmeasured))
	}
	for _, s := range services {
		r.Services = append(r.Services, ServiceRow{Service: s.Name, BudgetMB: s.BudgetMB, PeakMB: s.PeakMB})
		switch {
		case s.PeakMB == nil:
			r.Notes = append(r.Notes, fmt.Sprintf("%s: highest memory not measured; budget %d MB (R-049)", s.Name, s.BudgetMB))
		case *s.PeakMB > float64(s.BudgetMB):
			r.Problems = append(r.Problems, fmt.Sprintf("%s used up to %.0f MB, above its budget of %d MB (R-049)", s.Name, *s.PeakMB, s.BudgetMB))
		}
	}
	sort.Strings(r.Problems)
	return r
}

// PreviousMonth is the calendar month before now, in UTC.
func PreviousMonth(now time.Time) string {
	first := time.Date(now.UTC().Year(), now.UTC().Month(), 1, 0, 0, 0, 0, time.UTC)
	return first.AddDate(0, -1, 0).Format("2006-01")
}

// ValidMonth says whether s is a month written YYYY-MM.
func ValidMonth(s string) bool { return monthForm.MatchString(s) }

func bytesReader(b []byte) *bytes.Reader { return bytes.NewReader(b) }

func firstLine(s string) string {
	if i := strings.IndexByte(s, '\n'); i >= 0 {
		return s[:i]
	}
	return s
}
