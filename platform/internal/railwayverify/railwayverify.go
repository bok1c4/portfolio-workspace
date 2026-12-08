// Package railwayverify reads what is set on the Railway project through
// Railway's API and compares it with the settings `platformctl railway plan`
// prints from the descriptions (design, "Railway rules"; R-026, R-027,
// R-031, R-052; task T-18). The settings are typed into Railway by the owner;
// this is what ties them back.
//
// Every request is a GraphQL query, never a mutation. What each field means
// was seen with the repository's Railway key in the `confirm` run of
// 2026-12-05 (OQ-063 (h)). The workspace's id is read on the way to the
// usage limits and never returned or printed.
package railwayverify

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"regexp"
	"sort"
	"strings"
	"time"

	"github.com/bok1c4/portfolio-workspace/platform/internal/railwayplan"
)

// DefaultAPI is Railway's public GraphQL API.
const DefaultAPI = "https://backboard.railway.com/graphql/v2"

// The account limits R-031 and R-052 ask for, in USD a month (owner, OQ-017).
const (
	AlertUSD     = 5
	HardLimitUSD = 10
)

// Service is one service as Railway shows it in the environment.
type Service struct {
	ID            string
	Name          string
	Sleeping      bool
	WatchPatterns []string
	RootDirectory string
	// DockerfilePath is the Dockerfile Railway builds from, relative to the
	// root folder; empty when Railway reports none.
	DockerfilePath string
	Image          string // set when the service runs an image, not a repository
}

// Trigger is a deploy trigger of the environment.
type Trigger struct {
	ServiceID   string
	Branch      string
	CheckSuites bool // Railway's "Wait for CI"
}

// Account is everything one reading found.
type Account struct {
	Services  []Service
	Volumes   int
	Triggers  []Trigger
	SoftLimit *int // the usage alert, USD
	HardLimit *int // the hard limit, USD
}

// Problem is one difference. Rule is the requirement it breaks.
type Problem struct {
	Subject string
	Message string
	Rule    string
}

func (p Problem) String() string { return fmt.Sprintf("%s: %s (%s)", p.Subject, p.Message, p.Rule) }

// Result is a comparison: the problems, and the planned services that do
// not exist on Railway yet, which is allowed (a service is created by the
// owner, sometimes later than its description; ask-boris R-039).
type Result struct {
	Problems   []Problem
	NotCreated []string
}

func norm(p string) string { return strings.TrimPrefix(strings.TrimSpace(p), "/") }

func sameSet(a, b []string) bool {
	x, y := make([]string, len(a)), make([]string, len(b))
	for i, s := range a {
		x[i] = norm(s)
	}
	for i, s := range b {
		y[i] = norm(s)
	}
	sort.Strings(x)
	sort.Strings(y)
	return strings.Join(x, "\n") == strings.Join(y, "\n")
}

// Compare holds the account to the plans.
func Compare(plans []railwayplan.Plan, acc Account) Result {
	var r Result
	add := func(subject, msg, rule string) {
		r.Problems = append(r.Problems, Problem{subject, msg, rule})
	}
	byName := map[string]railwayplan.Plan{}
	for _, p := range plans {
		byName[p.Service] = p
	}
	triggers := map[string][]Trigger{}
	for _, t := range acc.Triggers {
		triggers[t.ServiceID] = append(triggers[t.ServiceID], t)
	}
	seen := map[string]bool{}
	for _, s := range acc.Services {
		seen[s.Name] = true
		p, ok := byName[s.Name]
		if !ok {
			add(s.Name, "service on Railway that no description names: a database, a telemetry stack or a service nobody described", "R-027")
			continue
		}
		if s.Image != "" {
			add(s.Name, "runs an image, not this repository: only a project's own code deploys to Railway", "R-027")
		}
		if !s.Sleeping {
			add(s.Name, "sleeping when idle is off", "R-026")
		}
		if norm(s.RootDirectory) != norm(p.RootFolder) {
			add(s.Name, fmt.Sprintf("root folder is %q, the plan says %q", norm(s.RootDirectory), p.RootFolder), "R-001")
		}
		if p.DockerfilePath != "" && norm(s.DockerfilePath) != norm(p.DockerfilePath) {
			add(s.Name, fmt.Sprintf("Dockerfile path is %q, the plan says %q", norm(s.DockerfilePath), p.DockerfilePath), "R-001")
		}
		if !sameSet(s.WatchPatterns, p.WatchPaths) {
			add(s.Name, fmt.Sprintf("watch paths are %v, the plan says %v", s.WatchPatterns, p.WatchPaths), "R-001")
		}
		ts := triggers[s.ID]
		if len(ts) == 0 {
			add(s.Name, "no deploy trigger: it does not deploy from main", "R-002")
		}
		for _, t := range ts {
			if t.Branch != p.Branch {
				add(s.Name, fmt.Sprintf("deploys from branch %q, the plan says %q", t.Branch, p.Branch), "R-002")
			}
			if !t.CheckSuites {
				add(s.Name, "\"Wait for CI\" is off, so a deploy does not wait for the gate", "R-004")
			}
		}
	}
	for _, p := range plans {
		if !seen[p.Service] {
			r.NotCreated = append(r.NotCreated, p.Service+" ("+p.Project+")")
		}
	}
	if acc.Volumes > 0 {
		add("project", fmt.Sprintf("%d volume(s) on the project: nothing stateful runs on Railway", acc.Volumes), "R-027")
	}
	switch {
	case acc.SoftLimit == nil:
		add("account", "no usage alert is set", "R-031")
	case *acc.SoftLimit != AlertUSD:
		add("account", fmt.Sprintf("the usage alert is at %d USD, not %d", *acc.SoftLimit, AlertUSD), "R-031")
	}
	switch {
	case acc.HardLimit == nil:
		add("account", "no hard limit is set", "R-052")
	case *acc.HardLimit != HardLimitUSD:
		add("account", fmt.Sprintf("the hard limit is at %d USD, not %d", *acc.HardLimit, HardLimitUSD), "R-052")
	}
	sort.SliceStable(r.Problems, func(i, j int) bool { return r.Problems[i].String() < r.Problems[j].String() })
	sort.Strings(r.NotCreated)
	return r
}

// Client reads one project and environment through Railway's API, with a
// workspace key sent as a bearer token. Errors name the step and the HTTP
// status, never an answer's body, which could hold a name or an id.
type Client struct {
	API         string
	Token       string
	Project     string
	Environment string
	HTTP        *http.Client
}

// ErrRead is wrapped by every error of a reading that could not be made.
var ErrRead = errors.New("cannot read the Railway project")

var idForm = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)

// Read takes one reading of the account.
func (c Client) Read(ctx context.Context) (Account, error) {
	if !idForm.MatchString(c.Project) || !idForm.MatchString(c.Environment) {
		return Account{}, fmt.Errorf("%w: the project and environment must be Railway ids", ErrRead)
	}
	var acc Account

	var proj struct {
		Project struct {
			WorkspaceID string `json:"workspaceId"`
			Services    struct {
				Edges []struct {
					Node struct{ ID, Name string } `json:"node"`
				} `json:"edges"`
			} `json:"services"`
			Volumes struct {
				Edges []json.RawMessage `json:"edges"`
			} `json:"volumes"`
		} `json:"project"`
	}
	if err := c.query(ctx, "project", fmt.Sprintf(`{ project(id: %q) { workspaceId services { edges { node { id name } } } volumes { edges { node { id } } } } }`, c.Project), &proj); err != nil {
		return Account{}, err
	}
	acc.Volumes = len(proj.Project.Volumes.Edges)

	for _, e := range proj.Project.Services.Edges {
		var si struct {
			ServiceInstance *struct {
				SleepApplication *bool    `json:"sleepApplication"`
				WatchPatterns    []string `json:"watchPatterns"`
				RootDirectory    *string  `json:"rootDirectory"`
				DockerfilePath   *string  `json:"dockerfilePath"`
				Source           *struct {
					Image *string `json:"image"`
				} `json:"source"`
			} `json:"serviceInstance"`
		}
		q := fmt.Sprintf(`{ serviceInstance(environmentId: %q, serviceId: %q) { sleepApplication watchPatterns rootDirectory dockerfilePath source { image } } }`, c.Environment, e.Node.ID)
		if err := c.query(ctx, "serviceInstance", q, &si); err != nil {
			return Account{}, err
		}
		s := Service{ID: e.Node.ID, Name: e.Node.Name}
		if i := si.ServiceInstance; i != nil {
			if i.SleepApplication != nil {
				s.Sleeping = *i.SleepApplication
			}
			s.WatchPatterns = i.WatchPatterns
			if i.RootDirectory != nil {
				s.RootDirectory = *i.RootDirectory
			}
			if i.DockerfilePath != nil {
				s.DockerfilePath = *i.DockerfilePath
			}
			if i.Source != nil && i.Source.Image != nil {
				s.Image = *i.Source.Image
			}
		}
		acc.Services = append(acc.Services, s)
	}

	var env struct {
		Environment struct {
			DeploymentTriggers struct {
				Edges []struct {
					Node struct {
						Branch      string  `json:"branch"`
						CheckSuites bool    `json:"checkSuites"`
						ServiceID   *string `json:"serviceId"`
					} `json:"node"`
				} `json:"edges"`
			} `json:"deploymentTriggers"`
		} `json:"environment"`
	}
	if err := c.query(ctx, "environment", fmt.Sprintf(`{ environment(id: %q) { deploymentTriggers { edges { node { branch checkSuites serviceId } } } } }`, c.Environment), &env); err != nil {
		return Account{}, err
	}
	for _, e := range env.Environment.DeploymentTriggers.Edges {
		t := Trigger{Branch: e.Node.Branch, CheckSuites: e.Node.CheckSuites}
		if e.Node.ServiceID != nil {
			t.ServiceID = *e.Node.ServiceID
		}
		acc.Triggers = append(acc.Triggers, t)
	}

	ws := proj.Project.WorkspaceID
	if !regexp.MustCompile(`^[A-Za-z0-9-]{1,64}$`).MatchString(ws) {
		return Account{}, fmt.Errorf("%w: the project's workspace could not be read", ErrRead)
	}
	var lim struct {
		Workspace struct {
			Customer struct {
				UsageLimit *struct {
					SoftLimit *int `json:"softLimit"`
					HardLimit *int `json:"hardLimit"`
				} `json:"usageLimit"`
			} `json:"customer"`
		} `json:"workspace"`
	}
	if err := c.query(ctx, "usage limits", fmt.Sprintf(`{ workspace(workspaceId: %q) { customer { usageLimit { softLimit hardLimit } } } }`, ws), &lim); err != nil {
		return Account{}, err
	}
	if u := lim.Workspace.Customer.UsageLimit; u != nil {
		acc.SoftLimit, acc.HardLimit = u.SoftLimit, u.HardLimit
	}
	return acc, nil
}

func (c Client) query(ctx context.Context, step, q string, into any) error {
	if strings.Contains(strings.ToLower(q), "mutation") {
		return fmt.Errorf("%w: %s: only queries are sent", ErrRead, step)
	}
	body, _ := json.Marshal(map[string]string{"query": q})
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, c.API, bytes.NewReader(body))
	if err != nil {
		return fmt.Errorf("%w: %s: the request cannot be made", ErrRead, step)
	}
	req.Header.Set("Authorization", "Bearer "+c.Token)
	req.Header.Set("Content-Type", "application/json")
	hc := c.HTTP
	if hc == nil {
		hc = &http.Client{Timeout: 30 * time.Second}
	}
	resp, err := hc.Do(req)
	if err != nil {
		return fmt.Errorf("%w: %s: no answer", ErrRead, step)
	}
	defer resp.Body.Close()
	raw, err := io.ReadAll(io.LimitReader(resp.Body, 1<<20))
	if err != nil {
		return fmt.Errorf("%w: %s: the answer cannot be read", ErrRead, step)
	}
	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("%w: %s: HTTP %d", ErrRead, step, resp.StatusCode)
	}
	var env struct {
		Data   json.RawMessage   `json:"data"`
		Errors []json.RawMessage `json:"errors"`
	}
	if err := json.Unmarshal(raw, &env); err != nil {
		return fmt.Errorf("%w: %s: the answer is not JSON", ErrRead, step)
	}
	if len(env.Errors) > 0 || len(env.Data) == 0 || string(env.Data) == "null" {
		return fmt.Errorf("%w: %s: Railway refused the query", ErrRead, step)
	}
	if err := json.Unmarshal(env.Data, into); err != nil {
		return fmt.Errorf("%w: %s: the answer is not the shape expected", ErrRead, step)
	}
	return nil
}
