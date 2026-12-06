// Package neonusage reads how much of a Neon project's free plan the month
// has used, without connecting to its database, and says when the month's
// pace or use calls for a warning (platform SPEC R-061; contract C-011, rule
// C011-15; docs/design-databases.md, "The daily reading"; task T-30).
//
// It asks Neon's API for the project and its computes. What the answers
// mean is read from Neon's pages (2026-12-06) and is unconfirmed until the
// first reading with the owner's key (OQ-070):
//
//   - project.active_time_seconds: the wall-clock seconds the project's
//     computes were active in the current consumption period;
//   - project.consumption_period_start, _end: that period;
//   - project.synthetic_storage_size: the storage counted, in bytes;
//   - endpoints[].autoscaling_limit_max_cu: the largest size a compute may
//     grow to.
//
// Compute-hours are counted as active hours times the largest size any
// compute may reach. That can only overstate what was used, so it errs
// toward a warning. A field that is missing is a problem, never a zero.
package neonusage

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"strings"
	"time"
)

// The free plan's limits for one Neon project (Neon's plans page,
// 2026-12-06; C011-15). Storage is taken as 10^9 bytes, the smaller reading
// of "1 GB", so a warning comes early rather than late.
const (
	ComputeHoursLimit = 100.0
	StorageLimitBytes = 1_000_000_000
	// FixedComputeUnits is the size the design fixes every compute at.
	FixedComputeUnits = 0.25
	// HalfShare is R-061's starting value: more than half of a limit used.
	HalfShare = 0.5
	// MinElapsed keeps the first hours of a period from being carried
	// forward to an absurd month: the pace is never taken over less.
	MinElapsed = 24 * time.Hour
)

// DefaultAPI is Neon's API.
const DefaultAPI = "https://console.neon.tech/api/v2"

// Usage is what one reading found.
type Usage struct {
	ProjectID     string
	PeriodStart   time.Time
	PeriodEnd     time.Time
	ActiveSeconds float64
	StorageBytes  float64
	MaxCU         float64 // the largest size any compute may reach
}

// ComputeHours is the compute-hours used so far in the period.
func (u Usage) ComputeHours() float64 { return u.ActiveSeconds / 3600 * u.MaxCU }

// ProjectedComputeHours carries the period's use so far forward to its end
// at the same pace. now is clipped to the period.
func (u Usage) ProjectedComputeHours(now time.Time) float64 {
	total := u.PeriodEnd.Sub(u.PeriodStart)
	elapsed := now.Sub(u.PeriodStart)
	if elapsed > total {
		elapsed = total
	}
	if elapsed < MinElapsed {
		elapsed = MinElapsed
	}
	if total <= 0 {
		return u.ComputeHours()
	}
	return u.ComputeHours() * float64(total) / float64(elapsed)
}

// Problems are what calls for a warning to the owner (R-061). None means
// the reading is within every limit and pace.
func (u Usage) Problems(now time.Time) []string {
	var out []string
	if u.MaxCU > FixedComputeUnits {
		out = append(out, fmt.Sprintf("a compute may grow to %.2f CU, above the fixed %.2f CU of the design: the month's hours can go %.0f times faster", u.MaxCU, FixedComputeUnits, u.MaxCU/FixedComputeUnits))
	}
	if p := u.ProjectedComputeHours(now); p > ComputeHoursLimit {
		out = append(out, fmt.Sprintf("at this pace the period ends at %.1f compute-hours, above the plan's %.0f", p, ComputeHoursLimit))
	}
	if h := u.ComputeHours(); h > HalfShare*ComputeHoursLimit {
		out = append(out, fmt.Sprintf("%.1f of the plan's %.0f compute-hours are used, more than half", h, ComputeHoursLimit))
	}
	if u.StorageBytes > HalfShare*StorageLimitBytes {
		out = append(out, fmt.Sprintf("%.0f MB of the plan's %.0f MB of storage are used, more than half", u.StorageBytes/1e6, float64(StorageLimitBytes)/1e6))
	}
	return out
}

// Client reads one project through Neon's API. The key is sent as a bearer
// token and never written anywhere: errors name the request and the HTTP
// status, never a body.
type Client struct {
	API  string
	Key  string
	HTTP *http.Client
}

// ErrRead is wrapped by every error of a reading that could not be made.
var ErrRead = errors.New("cannot read the project from Neon's API")

// Read fetches the project and its computes and builds a Usage.
func (c Client) Read(ctx context.Context, projectID string) (Usage, error) {
	if projectID == "" || strings.ContainsAny(projectID, "/?#") {
		return Usage{}, fmt.Errorf("%w: the project id %q is not one", ErrRead, projectID)
	}
	var proj struct {
		Project map[string]json.RawMessage `json:"project"`
	}
	if err := c.get(ctx, "/projects/"+url.PathEscape(projectID), &proj); err != nil {
		return Usage{}, err
	}
	var eps struct {
		Endpoints []map[string]json.RawMessage `json:"endpoints"`
	}
	if err := c.get(ctx, "/projects/"+url.PathEscape(projectID)+"/endpoints", &eps); err != nil {
		return Usage{}, err
	}
	u := Usage{ProjectID: projectID}
	var missing []string
	num := func(m map[string]json.RawMessage, field string, into *float64) {
		raw, ok := m[field]
		if !ok || string(raw) == "null" || json.Unmarshal(raw, into) != nil {
			missing = append(missing, field)
		}
	}
	when := func(field string, into *time.Time) {
		var s string
		raw, ok := proj.Project[field]
		if !ok || json.Unmarshal(raw, &s) != nil {
			missing = append(missing, field)
			return
		}
		t, err := time.Parse(time.RFC3339, s)
		if err != nil {
			missing = append(missing, field)
			return
		}
		*into = t
	}
	if proj.Project == nil {
		return Usage{}, fmt.Errorf("%w: the answer holds no project", ErrRead)
	}
	num(proj.Project, "active_time_seconds", &u.ActiveSeconds)
	num(proj.Project, "synthetic_storage_size", &u.StorageBytes)
	when("consumption_period_start", &u.PeriodStart)
	when("consumption_period_end", &u.PeriodEnd)
	if len(eps.Endpoints) == 0 {
		missing = append(missing, "endpoints")
	}
	for _, e := range eps.Endpoints {
		var cu float64
		num(e, "autoscaling_limit_max_cu", &cu)
		if cu > u.MaxCU {
			u.MaxCU = cu
		}
	}
	if len(missing) > 0 {
		return Usage{}, fmt.Errorf("%w: the answer lacks %s", ErrRead, strings.Join(missing, ", "))
	}
	if !u.PeriodEnd.After(u.PeriodStart) {
		return Usage{}, fmt.Errorf("%w: the consumption period ends before it starts", ErrRead)
	}
	return u, nil
}

func (c Client) get(ctx context.Context, path string, into any) error {
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, strings.TrimRight(c.API, "/")+path, nil)
	if err != nil {
		return fmt.Errorf("%w: %s: the request cannot be made", ErrRead, path)
	}
	req.Header.Set("Authorization", "Bearer "+c.Key)
	req.Header.Set("Accept", "application/json")
	hc := c.HTTP
	if hc == nil {
		hc = &http.Client{Timeout: 30 * time.Second}
	}
	resp, err := hc.Do(req)
	if err != nil {
		return fmt.Errorf("%w: %s: no answer", ErrRead, path)
	}
	defer resp.Body.Close()
	body, err := io.ReadAll(io.LimitReader(resp.Body, 1<<20))
	if err != nil {
		return fmt.Errorf("%w: %s: the answer cannot be read", ErrRead, path)
	}
	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("%w: %s: HTTP %d", ErrRead, path, resp.StatusCode)
	}
	if err := json.Unmarshal(body, into); err != nil {
		return fmt.Errorf("%w: %s: the answer is not the JSON expected", ErrRead, path)
	}
	return nil
}
