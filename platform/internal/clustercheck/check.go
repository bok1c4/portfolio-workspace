package clustercheck

import (
	"fmt"
	"sort"
	"strings"
)

// RepoURL is the only repository the cluster reads (design decision (a)).
const RepoURL = "https://github.com/bok1c4/portfolio-workspace.git"

// Problem is one thing that stops a change from being merged.
type Problem struct {
	Where string
	What  string
}

func (p Problem) String() string { return p.Where + ": " + p.What }

// workloadKinds hold a pod template, and how many pods each runs.
var workloadKinds = map[string]bool{
	"Deployment": true, "StatefulSet": true, "DaemonSet": true,
	"ReplicaSet": true, "Job": true, "CronJob": true, "Pod": true,
}

func podSpec(o Object) map[string]any {
	switch o.Kind {
	case "Pod":
		s, _ := dig(o.Body, "spec").(map[string]any)
		return s
	case "CronJob":
		s, _ := dig(o.Body, "spec", "jobTemplate", "spec", "template", "spec").(map[string]any)
		return s
	default:
		s, _ := dig(o.Body, "spec", "template", "spec").(map[string]any)
		return s
	}
}

// replicas: a missing count is 1; a DaemonSet runs one pod on the one node.
func replicas(o Object) int64 {
	switch o.Kind {
	case "Deployment", "StatefulSet", "ReplicaSet":
		switch n := dig(o.Body, "spec", "replicas").(type) {
		case int:
			return int64(n)
		case int64:
			return n
		}
	}
	return 1
}

// Usage is the memory the declared state may take.
type Usage struct {
	Workloads []WorkloadUsage
	Total     int64 // the workloads' limits, without the system allowance
}

// WorkloadUsage is one workload's share.
type WorkloadUsage struct {
	Where string
	Bytes int64
}

// Check applies every rule to the rendered objects. expectedTags maps each
// repository of cluster.yaml's images to the tag its sources give.
// cloudflaredIngress is the ingress list of apps/cloudflared/config.yaml.
func Check(cfg *Config, objs []Object, expectedTags map[string]string, cloudflaredIngress []map[string]any) ([]Problem, Usage) {
	var ps []Problem
	var u Usage
	for _, o := range objs {
		where := fmt.Sprintf("%s: %s %s", o.Source, o.Kind, o.Name)
		if o.Kind == "Application" {
			ps = append(ps, checkApplication(where, o)...)
			continue
		}
		if !workloadKinds[o.Kind] {
			continue
		}
		spec := podSpec(o)
		if spec == nil {
			ps = append(ps, Problem{where, "has no pod template"})
			continue
		}
		var sum, maxInit int64
		for _, part := range []string{"initContainers", "containers"} {
			for _, c := range list(spec[part]) {
				cname := str(dig(c, "name"))
				cwhere := fmt.Sprintf("%s, container %s", where, cname)
				ps = append(ps, checkImage(cwhere, str(dig(c, "image")), expectedTags)...)
				limit := str(dig(c, "resources", "limits", "memory"))
				request := str(dig(c, "resources", "requests", "memory"))
				if limit == "" || request == "" {
					ps = append(ps, Problem{cwhere, "states no memory request and limit (R-065, R-069)"})
					continue
				}
				n, err := ParseBytes(limit)
				if err != nil {
					ps = append(ps, Problem{cwhere, err.Error()})
					continue
				}
				if _, err := ParseBytes(request); err != nil {
					ps = append(ps, Problem{cwhere, err.Error()})
					continue
				}
				if part == "containers" {
					sum += n
				} else if n > maxInit {
					maxInit = n
				}
			}
		}
		// A pod needs its containers' sum, or its largest init container
		// while that runs, whichever is more.
		pod := max(sum, maxInit) * replicas(o)
		u.Workloads = append(u.Workloads, WorkloadUsage{where, pod})
		u.Total += pod
	}
	allowed, _ := ParseBytes(cfg.Capacity.MemoryLimitTotal)
	system, _ := ParseBytes(cfg.Capacity.SystemAllowance)
	if u.Total+system > allowed {
		ps = append(ps, Problem{ConfigRelPath, fmt.Sprintf("the memory limits add up to %s with the system allowance of %s, above the %s allowed (R-069)",
			FormatBytes(u.Total+system), FormatBytes(system), FormatBytes(allowed))})
	}
	ps = append(ps, checkRoutes(cfg, cloudflaredIngress)...)
	sort.SliceStable(ps, func(i, j int) bool { return ps[i].Where < ps[j].Where })
	return ps, u
}

// checkImage: another party's image is named by its digest, so that the
// code that runs cannot change under a tag (R-065, design "Pinning"); the
// workspace's own images carry the tag their sources give (R-076); never
// latest, never no tag.
func checkImage(where, image string, expectedTags map[string]string) []Problem {
	if image == "" {
		return []Problem{{where, "names no image"}}
	}
	if name, _, ok := strings.Cut(image, "@sha256:"); ok {
		repo := name
		if c := strings.LastIndex(name, ":"); c > strings.LastIndex(name, "/") {
			repo = name[:c]
		}
		if _, own := expectedTags[repo]; own {
			return []Problem{{where, fmt.Sprintf("image %s: the workspace's own images are named by their tree- tag, not a digest", image)}}
		}
		return nil
	}
	slash := strings.LastIndex(image, "/")
	colon := strings.LastIndex(image, ":")
	if colon <= slash {
		return []Problem{{where, fmt.Sprintf("image %s has no tag; name a fixed version (R-065)", image)}}
	}
	repo, tag := image[:colon], image[colon+1:]
	if tag == "latest" {
		return []Problem{{where, fmt.Sprintf("image %s uses the moving tag latest; name a fixed version (R-065)", image)}}
	}
	want, own := expectedTags[repo]
	if !own {
		return []Problem{{where, fmt.Sprintf("image %s is another party's: name it by digest as well, %s@sha256:... (R-065)", image, image)}}
	}
	if tag != want {
		return []Problem{{where, fmt.Sprintf("image %s: its sources give the tag %s (R-076; `platformctl cluster tag`)", image, want)}}
	}
	return nil
}

func checkApplication(where string, o Object) []Problem {
	var ps []Problem
	src := dig(o.Body, "spec", "source")
	if src == nil {
		return []Problem{{where, "has no single spec.source"}}
	}
	if got := str(dig(src, "repoURL")); got != RepoURL {
		ps = append(ps, Problem{where, fmt.Sprintf("reads %q; the cluster reads only %s (design decision (a))", got, RepoURL)})
	}
	if got := str(dig(src, "targetRevision")); got != "main" {
		ps = append(ps, Problem{where, fmt.Sprintf("follows %q; the cluster follows main only (R-064)", got)})
	}
	if p := str(dig(src, "path")); !strings.HasPrefix(p, "platform/cluster/") {
		ps = append(ps, Problem{where, fmt.Sprintf("path %q is outside platform/cluster/", p)})
	}
	auto := dig(o.Body, "spec", "syncPolicy", "automated")
	if dig(auto, "prune") != true || dig(auto, "selfHeal") != true {
		ps = append(ps, Problem{where, "does not sync automatically with prune and selfHeal (R-064)"})
	}
	return ps
}

// checkRoutes: the tunnel publishes exactly cluster.yaml's addresses, in
// order, and answers 404 to everything else (R-072).
func checkRoutes(cfg *Config, ingress []map[string]any) []Problem {
	const where = "platform/cluster/apps/cloudflared/config.yaml"
	if len(ingress) != len(cfg.PublicAddresses)+1 {
		return []Problem{{where, fmt.Sprintf("has %d ingress rules; cluster.yaml lists %d public addresses, plus the final 404 rule (R-072)", len(ingress), len(cfg.PublicAddresses))}}
	}
	var ps []Problem
	for i, a := range cfg.PublicAddresses {
		host, svc := str(ingress[i]["hostname"]), str(ingress[i]["service"])
		if host != a.Host || svc != a.Service {
			ps = append(ps, Problem{where, fmt.Sprintf("rule %d is %s -> %s; cluster.yaml says %s -> %s (R-072)", i+1, host, svc, a.Host, a.Service)})
		}
		if len(ingress[i]) != 2 {
			ps = append(ps, Problem{where, fmt.Sprintf("rule %d has settings beyond hostname and service", i+1)})
		}
	}
	last := ingress[len(ingress)-1]
	if str(last["service"]) != "http_status:404" || len(last) != 1 {
		ps = append(ps, Problem{where, "the last rule must be only `service: http_status:404` (R-072)"})
	}
	return ps
}
