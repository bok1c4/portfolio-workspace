package railwayverify

import (
	"context"
	"fmt"
	"net/http"
	"time"
)

// StatusSleeping is the status Railway gives a service's active deployment
// while the service sleeps (seen in the confirm run of 2026-12-05, OQ-063).
const StatusSleeping = "SLEEPING"

// ServiceID finds a service of the project by its name.
func (c Client) ServiceID(ctx context.Context, name string) (string, error) {
	if !idForm.MatchString(c.Project) {
		return "", fmt.Errorf("%w: the project must be a Railway id", ErrRead)
	}
	var proj struct {
		Project struct {
			Services struct {
				Edges []struct {
					Node struct{ ID, Name string } `json:"node"`
				} `json:"edges"`
			} `json:"services"`
		} `json:"project"`
	}
	if err := c.query(ctx, "project", fmt.Sprintf(`{ project(id: %q) { services { edges { node { id name } } } } }`, c.Project), &proj); err != nil {
		return "", err
	}
	for _, e := range proj.Project.Services.Edges {
		if e.Node.Name == name {
			return e.Node.ID, nil
		}
	}
	return "", fmt.Errorf("%w: no service %q on the project", ErrRead, name)
}

// DeploymentStatus is the status of the service's active deployment, the
// one serving. Not the newest deployment: Railway records a deployment with
// the status SKIPPED for every commit on main outside the service's watch
// paths, so the newest is often one that never ran (seen in the first
// weekly run, 2026-12-07). With several active deployments it gives
// SLEEPING only when every one sleeps, else the first that does not.
func (c Client) DeploymentStatus(ctx context.Context, serviceID string) (string, error) {
	if !idForm.MatchString(c.Project) || !idForm.MatchString(c.Environment) || !idForm.MatchString(serviceID) {
		return "", fmt.Errorf("%w: the project, environment and service must be Railway ids", ErrRead)
	}
	var d struct {
		ServiceInstance *struct {
			ActiveDeployments []struct {
				Status string `json:"status"`
			} `json:"activeDeployments"`
		} `json:"serviceInstance"`
	}
	q := fmt.Sprintf(`{ serviceInstance(environmentId: %q, serviceId: %q) { activeDeployments { status } } }`,
		c.Environment, serviceID)
	if err := c.query(ctx, "active deployments", q, &d); err != nil {
		return "", err
	}
	if d.ServiceInstance == nil || len(d.ServiceInstance.ActiveDeployments) == 0 {
		return "", fmt.Errorf("%w: the service has no active deployment", ErrRead)
	}
	for _, a := range d.ServiceInstance.ActiveDeployments {
		if a.Status != StatusSleeping {
			if a.Status == "" {
				return "", fmt.Errorf("%w: an active deployment has no status", ErrRead)
			}
			return a.Status, nil
		}
	}
	return StatusSleeping, nil
}

// SleepTest is R-026's second criterion: after one request and no other,
// the service is asleep within Limit. It then wakes the service with a
// second request and measures how long the answer took.
type SleepTest struct {
	Client  Client
	Service string // the service's name on Railway
	URL     string // an address of the service that answers 200
	Limit   time.Duration
	Every   time.Duration
	HTTP    *http.Client
	// Sleep and Now are the clock; tests replace them.
	Sleep func(context.Context, time.Duration) error
	Now   func() time.Time
}

// SleepResult is what one run found.
type SleepResult struct {
	Asleep  bool
	AfterIt time.Duration // from the first request to the first reading of SLEEPING
	Wake    time.Duration // the second request's answer time, once asleep
	Status  string        // the last status read
}

func (t SleepTest) request(ctx context.Context) (time.Duration, error) {
	hc := t.HTTP
	if hc == nil {
		hc = &http.Client{Timeout: 60 * time.Second}
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, t.URL, nil)
	if err != nil {
		return 0, fmt.Errorf("the service's address cannot be asked")
	}
	start := t.Now()
	resp, err := hc.Do(req)
	if err != nil {
		return 0, fmt.Errorf("the service did not answer")
	}
	resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return 0, fmt.Errorf("the service answered HTTP %d", resp.StatusCode)
	}
	return t.Now().Sub(start), nil
}

// Run carries out the test. An error means it could not be carried out; a
// result with Asleep false means the service did not sleep within Limit.
func (t SleepTest) Run(ctx context.Context) (SleepResult, error) {
	var r SleepResult
	id, err := t.Client.ServiceID(ctx, t.Service)
	if err != nil {
		return r, err
	}
	if _, err := t.request(ctx); err != nil {
		return r, fmt.Errorf("first request: %v", err)
	}
	start := t.Now()
	for {
		if err := t.Sleep(ctx, t.Every); err != nil {
			return r, err
		}
		status, err := t.Client.DeploymentStatus(ctx, id)
		if err != nil {
			return r, err
		}
		r.Status = status
		if status == StatusSleeping {
			r.Asleep = true
			r.AfterIt = t.Now().Sub(start)
			break
		}
		if t.Now().Sub(start) >= t.Limit {
			return r, nil
		}
	}
	wake, err := t.request(ctx)
	if err != nil {
		return r, fmt.Errorf("the request that should wake it: %v", err)
	}
	r.Wake = wake
	return r, nil
}

// SleepFor waits d or until ctx ends.
func SleepFor(ctx context.Context, d time.Duration) error {
	timer := time.NewTimer(d)
	defer timer.Stop()
	select {
	case <-ctx.Done():
		return ctx.Err()
	case <-timer.C:
		return nil
	}
}
