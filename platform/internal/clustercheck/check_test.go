package clustercheck

import (
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
)

const cfgYAML = `
capacity:
  memory_limit_total: 1Gi
  disk_total: 100Gi
  system_allowance: 256Mi
public_addresses:
  - host: health.bok1c4.com
    service: http://health.platform.svc.cluster.local:8080
images:
  - name: health
    repository: ghcr.io/bok1c4/portfolio-health
    context: platform
    dockerfile: platform/cmd/health/Dockerfile
    sources: [platform/cmd/health, platform/go.mod]
    test: go test ./cmd/health/...
`

func testConfig(t *testing.T) *Config {
	t.Helper()
	p := filepath.Join(t.TempDir(), "cluster.yaml")
	if err := os.WriteFile(p, []byte(cfgYAML), 0o600); err != nil {
		t.Fatal(err)
	}
	c, err := LoadConfig(p)
	if err != nil {
		t.Fatal(err)
	}
	return c
}

func parse(t *testing.T, docs string) []Object {
	t.Helper()
	objs, err := ParseManifests("apps/x", strings.NewReader(docs))
	if err != nil {
		t.Fatal(err)
	}
	return objs
}

var goodRoutes = []map[string]any{
	{"hostname": "health.bok1c4.com", "service": "http://health.platform.svc.cluster.local:8080"},
	{"service": "http_status:404"},
}

var tags = map[string]string{"ghcr.io/bok1c4/portfolio-health": "tree-0123456789abcdef"}

func deployment(image, limit string, replicas int) string {
	res := ""
	if limit != "" {
		res = "\n        resources: {requests: {memory: 16Mi}, limits: {memory: " + limit + "}}"
	}
	return `apiVersion: apps/v1
kind: Deployment
metadata: {name: web}
spec:
  replicas: ` + strconv.Itoa(replicas) + `
  template:
    spec:
      containers:
      - name: web
        image: ` + image + res + "\n"
}

func problems(t *testing.T, docs string, routes []map[string]any) []Problem {
	t.Helper()
	ps, _ := Check(testConfig(t), parse(t, docs), tags, routes)
	return ps
}

func wantProblem(t *testing.T, ps []Problem, fragment string) {
	t.Helper()
	for _, p := range ps {
		if strings.Contains(p.String(), fragment) {
			return
		}
	}
	t.Fatalf("no problem mentions %q; got %v", fragment, ps)
}

func TestR065GoodWorkloadPasses(t *testing.T) {
	if ps := problems(t, deployment("docker.io/cloudflare/cloudflared:2026.12.0@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "128Mi", 1), goodRoutes); len(ps) != 0 {
		t.Fatalf("problems: %v", ps)
	}
}

func TestR065ContainerWithoutMemoryLimitIsRefused(t *testing.T) {
	wantProblem(t, problems(t, deployment("docker.io/x/y:1.0", "", 1), goodRoutes), "states no memory request and limit")
}

func TestR065InitContainerWithoutLimitIsRefused(t *testing.T) {
	docs := `apiVersion: batch/v1
kind: Job
metadata: {name: once}
spec:
  template:
    spec:
      initContainers:
      - {name: prep, image: "docker.io/x/y:1.0"}
      containers:
      - {name: run, image: "docker.io/x/y:1.0", resources: {requests: {memory: 8Mi}, limits: {memory: 8Mi}}}
`
	wantProblem(t, problems(t, docs, goodRoutes), "container prep")
}

func TestR065LatestOrMissingTagIsRefused(t *testing.T) {
	wantProblem(t, problems(t, deployment("docker.io/x/y:latest", "8Mi", 1), goodRoutes), "moving tag latest")
	wantProblem(t, problems(t, deployment("docker.io/x/y", "8Mi", 1), goodRoutes), "has no tag")
	wantProblem(t, problems(t, deployment("localhost:5000/y", "8Mi", 1), goodRoutes), "has no tag")
}

func TestR065AnotherPartysImageNeedsADigest(t *testing.T) {
	wantProblem(t, problems(t, deployment("docker.io/x/y:1.0", "8Mi", 1), goodRoutes), "name it by digest")
	if ps := problems(t, deployment("docker.io/x/y:1.0@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "8Mi", 1), goodRoutes); len(ps) != 0 {
		t.Fatalf("tag and digest: %v", ps)
	}
	wantProblem(t, problems(t, deployment("ghcr.io/bok1c4/portfolio-health:tree-0123456789abcdef@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "8Mi", 1), goodRoutes), "not a digest")
}

func TestR065DigestIsAccepted(t *testing.T) {
	img := "docker.io/x/y@sha256:" + strings.Repeat("a", 64)
	if ps := problems(t, deployment(img, "8Mi", 1), goodRoutes); len(ps) != 0 {
		t.Fatalf("problems: %v", ps)
	}
}

func TestR076OwnImageMustCarryItsSourcesTag(t *testing.T) {
	wantProblem(t, problems(t, deployment("ghcr.io/bok1c4/portfolio-health:tree-ffffffffffffffff", "8Mi", 1), goodRoutes), "its sources give the tag tree-0123456789abcdef")
	if ps := problems(t, deployment("ghcr.io/bok1c4/portfolio-health:tree-0123456789abcdef", "8Mi", 1), goodRoutes); len(ps) != 0 {
		t.Fatalf("problems: %v", ps)
	}
}

func TestR069SumAboveTheLimitIsRefused(t *testing.T) {
	// 1Gi allowed, 256Mi system allowance: 3 replicas of 300Mi is 1156Mi.
	wantProblem(t, problems(t, deployment("docker.io/x/y:1@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "300Mi", 3), goodRoutes), "above the 1024 MiB allowed")
	// 2 replicas of 300Mi with the allowance is 856Mi: fine.
	if ps := problems(t, deployment("docker.io/x/y:1@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "300Mi", 2), goodRoutes); len(ps) != 0 {
		t.Fatalf("problems: %v", ps)
	}
}

func TestR069InitContainerCountsOnlyWhenLarger(t *testing.T) {
	docs := `apiVersion: apps/v1
kind: Deployment
metadata: {name: w}
spec:
  template:
    spec:
      initContainers:
      - {name: i, image: "x/y:1", resources: {requests: {memory: 1Mi}, limits: {memory: 100Mi}}}
      containers:
      - {name: a, image: "x/y:1", resources: {requests: {memory: 1Mi}, limits: {memory: 30Mi}}}
      - {name: b, image: "x/y:1", resources: {requests: {memory: 1Mi}, limits: {memory: 20Mi}}}
`
	_, u := Check(testConfig(t), parse(t, docs), tags, goodRoutes)
	if u.Total != 100<<20 {
		t.Fatalf("total %d, want 100 MiB", u.Total)
	}
}

func TestR072RoutesMustMatchThePublicAddresses(t *testing.T) {
	extra := []map[string]any{goodRoutes[0], {"hostname": "argocd.bok1c4.com", "service": "http://argocd-server.argocd"}, goodRoutes[1]}
	wantProblem(t, problems(t, "", extra), "has 3 ingress rules")
	other := []map[string]any{{"hostname": "health.bok1c4.com", "service": "http://elsewhere:80"}, goodRoutes[1]}
	wantProblem(t, problems(t, "", other), "rule 1 is health.bok1c4.com -> http://elsewhere:80")
	noCatchAll := []map[string]any{goodRoutes[0], {"service": "http://health.platform.svc.cluster.local:8080"}}
	wantProblem(t, problems(t, "", noCatchAll), "last rule must be only")
}

func TestR064ApplicationMustFollowMainOfThisRepository(t *testing.T) {
	app := func(repo, rev, path string, auto string) string {
		return `apiVersion: argoproj.io/v1alpha1
kind: Application
metadata: {name: a}
spec:
  source: {repoURL: "` + repo + `", targetRevision: ` + rev + `, path: ` + path + `}
  syncPolicy: {automated: ` + auto + `}
`
	}
	ok := app(RepoURL, "main", "platform/cluster/apps/a", "{prune: true, selfHeal: true}")
	if ps := problems(t, ok, goodRoutes); len(ps) != 0 {
		t.Fatalf("problems: %v", ps)
	}
	wantProblem(t, problems(t, app("https://github.com/other/repo.git", "main", "platform/cluster/apps/a", "{prune: true, selfHeal: true}"), goodRoutes), "the cluster reads only")
	wantProblem(t, problems(t, app(RepoURL, "feature", "platform/cluster/apps/a", "{prune: true, selfHeal: true}"), goodRoutes), "follows main only")
	wantProblem(t, problems(t, app(RepoURL, "main", "ask-boris/deploy", "{prune: true, selfHeal: true}"), goodRoutes), "outside platform/cluster/")
	wantProblem(t, problems(t, app(RepoURL, "main", "platform/cluster/apps/a", "{prune: true}"), goodRoutes), "prune and selfHeal")
}

func TestR076TagFollowsTheSourcesOnly(t *testing.T) {
	img := Image{Name: "health", Sources: []string{"platform/cmd/health", "platform/go.mod"}}
	ids := map[string]string{"platform/cmd/health": "aaa", "platform/go.mod": "bbb"}
	treeOf := func(p string) (string, error) { return ids[p], nil }
	t1, err := Tag(img, treeOf)
	if err != nil {
		t.Fatal(err)
	}
	if !strings.HasPrefix(t1, "tree-") || len(t1) != len("tree-")+16 {
		t.Fatalf("tag %q", t1)
	}
	t2, _ := Tag(img, treeOf)
	if t1 != t2 {
		t.Fatal("same sources gave two tags")
	}
	ids["platform/go.mod"] = "ccc"
	if t3, _ := Tag(img, treeOf); t3 == t1 {
		t.Fatal("a changed source kept the tag")
	}
	ids["platform/go.mod"] = ""
	if _, err := Tag(img, treeOf); err == nil {
		t.Fatal("a source with no git object was accepted")
	}
}

func TestR069QuantitiesAreRead(t *testing.T) {
	for q, want := range map[string]int64{"512Mi": 512 << 20, "1Gi": 1 << 30, "128M": 128e6, "1048576": 1 << 20, "10Gi": 10 << 30} {
		got, err := ParseBytes(q)
		if err != nil || got != want {
			t.Errorf("%s: %d %v, want %d", q, got, err, want)
		}
	}
	for _, q := range []string{"", "1.5Gi", "-1Mi", "1Xi", "1e3"} {
		if _, err := ParseBytes(q); err == nil {
			t.Errorf("%q was accepted", q)
		}
	}
}

func TestConfigRefusesUnknownFieldsAndBadQuantities(t *testing.T) {
	dir := t.TempDir()
	for name, body := range map[string]string{
		"unknown.yaml": cfgYAML + "\nextra: 1\n",
		"badq.yaml":    strings.Replace(cfgYAML, "memory_limit_total: 1Gi", "memory_limit_total: lots", 1),
	} {
		p := filepath.Join(dir, name)
		_ = os.WriteFile(p, []byte(body), 0o600)
		if _, err := LoadConfig(p); err == nil {
			t.Errorf("%s was accepted", name)
		}
	}
}
