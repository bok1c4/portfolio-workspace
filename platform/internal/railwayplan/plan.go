// Package railwayplan builds the list of settings the owner types into
// Railway by hand for each Railway service (design, "Railway rules" and
// "Which service deploys"). Railway's configuration file cannot express
// sleeping, so `platformctl railway plan` prints them (R-026, ADR-0004) and
// the daily verification compares them with the host.
package railwayplan

import (
	"encoding/json"
	"fmt"
	"sort"
	"strings"

	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
)

// SharedLibWatchPath is watched by every service next to its own folder, so a
// change to the shared library redeploys it.
const SharedLibWatchPath = "platform/lib/**"

// RepositoryRoot is the root folder of a service built from the repository's
// root (ADR-0009). Railway may report it as "/" or as nothing.
const RepositoryRoot = "/"

// Plan is what to set on Railway for one service.
type Plan struct {
	Project    string `json:"project"`
	Service    string `json:"service"`
	RootFolder string `json:"root_folder"`
	// DockerfilePath is set only when platform knows it: for a description
	// with `build_paths` (ADR-0009). Otherwise the owner sets it by hand.
	DockerfilePath string   `json:"dockerfile_path,omitempty"`
	WatchPaths     []string `json:"watch_paths"`
	Branch         string   `json:"branch"`
	Sleeping       bool     `json:"sleeping"`
	WaitForCI      bool     `json:"wait_for_ci"`
	Volume         bool     `json:"volume"`
	Database       bool     `json:"database"`
	MemoryBudgetMB int      `json:"memory_budget_mb"`
}

// Build returns one plan per Railway description, sorted by project. Other
// targets are skipped. The descriptions must already have passed validation:
// a Railway description without a budget gets no plan.
func Build(descs []description.Loaded) []Plan {
	var plans []Plan
	for _, l := range descs {
		d := l.Desc
		if d == nil || d.Target != description.TargetRailway || d.MemoryBudgetMB == nil {
			continue
		}
		p := Plan{
			Project:        d.Project,
			Service:        d.Service,
			RootFolder:     d.Project,
			WatchPaths:     []string{d.Project + "/**", SharedLibWatchPath},
			Branch:         "main",
			Sleeping:       true,
			WaitForCI:      true,
			MemoryBudgetMB: *d.MemoryBudgetMB,
		}
		// ADR-0009: built from the repository's root, from the project's
		// Dockerfile, redeployed by a change to the project or to a path its
		// image is built from, and to nothing else.
		if len(d.BuildPaths) > 0 {
			p.RootFolder = RepositoryRoot
			p.DockerfilePath = d.Project + "/" + description.DockerfileName
			p.WatchPaths = append([]string{d.Project + "/**"}, d.BuildPaths...)
		}
		plans = append(plans, p)
	}
	sort.SliceStable(plans, func(i, j int) bool { return plans[i].Project < plans[j].Project })
	return plans
}

func onOff(b bool) string {
	if b {
		return "on"
	}
	return "off"
}

func noneYes(b bool) string {
	if b {
		return "yes"
	}
	return "none"
}

// Text formats the plans as plain text, in the order given.
func Text(plans []Plan) string {
	if len(plans) == 0 {
		return "no Railway descriptions\n"
	}
	var b strings.Builder
	for i, p := range plans {
		if i > 0 {
			b.WriteString("\n")
		}
		fmt.Fprintf(&b, "%s\n", p.Project)
		fmt.Fprintf(&b, "  service name:   %s\n", p.Service)
		fmt.Fprintf(&b, "  root folder:    %s\n", p.RootFolder)
		if p.DockerfilePath != "" {
			fmt.Fprintf(&b, "  dockerfile:     %s\n", p.DockerfilePath)
		}
		fmt.Fprintf(&b, "  watch paths:    %s\n", strings.Join(p.WatchPaths, "\n                  "))
		fmt.Fprintf(&b, "  branch:         %s\n", p.Branch)
		fmt.Fprintf(&b, "  sleeping:       %s\n", onOff(p.Sleeping))
		fmt.Fprintf(&b, "  wait for CI:    %s\n", onOff(p.WaitForCI))
		fmt.Fprintf(&b, "  volume:         %s\n", noneYes(p.Volume))
		fmt.Fprintf(&b, "  database:       %s\n", noneYes(p.Database))
		fmt.Fprintf(&b, "  memory budget:  %d MB\n", p.MemoryBudgetMB)
	}
	return b.String()
}

// JSON formats the plans as an indented JSON array; no plans give [].
func JSON(plans []Plan) ([]byte, error) {
	if plans == nil {
		plans = []Plan{}
	}
	raw, err := json.MarshalIndent(plans, "", "  ")
	if err != nil {
		return nil, err
	}
	return append(raw, '\n'), nil
}
