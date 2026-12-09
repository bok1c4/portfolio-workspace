package main

import (
	"bytes"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"os"
	osexec "os/exec"
	"path/filepath"
	"sort"
	"strings"

	"github.com/bok1c4/portfolio-workspace/platform/internal/clustercheck"
	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
	"gopkg.in/yaml.v3"
)

func init() {
	register("cluster check", runClusterCheck)
	register("cluster tag", runClusterTag)
	register("cluster images", runClusterImages)
}

// runClusterImages prints, as JSON lines, each image of cluster.yaml with
// the tag its sources give at --rev: what the `images` workflow builds.
func runClusterImages(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("cluster images", flag.ContinueOnError)
	fs.SetOutput(stderr)
	root := fs.String("root", "", "repository root (default: found upwards from the working directory)")
	rev := fs.String("rev", "HEAD", "the commit whose sources are hashed")
	if _, status, ok := parseInterleaved(fs, args); !ok {
		return status
	}
	r, err := clusterRoot(*root)
	if err != nil {
		fmt.Fprintf(stderr, "cluster images: %v\n", err)
		return exitProblems
	}
	cfg, err := clustercheck.LoadConfig(filepath.Join(r, filepath.FromSlash(clustercheck.ConfigRelPath)))
	if err != nil {
		fmt.Fprintf(stderr, "cluster images: %v\n", err)
		return exitProblems
	}
	enc := json.NewEncoder(stdout)
	for _, img := range cfg.Images {
		tag, err := clustercheck.Tag(img, gitTreeOf(r, *rev))
		if err != nil {
			fmt.Fprintf(stderr, "cluster images: %v\n", err)
			return exitProblems
		}
		_ = enc.Encode(map[string]string{
			"name": img.Name, "image": img.Repository + ":" + tag,
			"context": img.Context, "dockerfile": img.Dockerfile, "test": img.Test,
		})
	}
	return exitOK
}

const (
	clusterRelDir       = "platform/cluster"
	cloudflaredRelPath  = "platform/cluster/apps/cloudflared/config.yaml"
	kubernetesVersionKC = "1.37.3" // the k3s version of bootstrap/k3s.md
)

func clusterRoot(flagRoot string) (string, error) {
	if flagRoot != "" {
		return flagRoot, nil
	}
	wd, err := os.Getwd()
	if err != nil {
		return "", err
	}
	return description.FindRoot(wd)
}

// gitTreeOf returns the git object id of path at rev, in the repository at root.
func gitTreeOf(root, rev string) func(string) (string, error) {
	return func(path string) (string, error) {
		out, err := osexec.Command("git", "-C", root, "rev-parse", "--verify", "--quiet", rev+":"+path).Output()
		if err != nil {
			return "", fmt.Errorf("not in git at %s (commit it first)", rev)
		}
		return strings.TrimSpace(string(out)), nil
	}
}

func expectedTags(root, rev string, cfg *clustercheck.Config) (map[string]string, error) {
	tags := map[string]string{}
	for _, img := range cfg.Images {
		tag, err := clustercheck.Tag(img, gitTreeOf(root, rev))
		if err != nil {
			return nil, err
		}
		tags[img.Repository] = tag
	}
	return tags, nil
}

// runClusterTag prints the tag an image's sources give (R-076): what a pull
// request that changes the sources writes into the image's manifest, and
// what the `images` workflow pushes.
func runClusterTag(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("cluster tag", flag.ContinueOnError)
	fs.SetOutput(stderr)
	root := fs.String("root", "", "repository root (default: found upwards from the working directory)")
	rev := fs.String("rev", "HEAD", "the commit whose sources are hashed")
	full := fs.Bool("image", false, "print repository:tag instead of the tag")
	pos, status, ok := parseInterleaved(fs, args)
	if !ok {
		return status
	}
	if len(pos) != 1 {
		fmt.Fprintln(stderr, "usage: platformctl cluster tag [--rev REV] [--image] NAME")
		return exitUsage
	}
	r, err := clusterRoot(*root)
	if err != nil {
		fmt.Fprintf(stderr, "cluster tag: %v\n", err)
		return exitProblems
	}
	cfg, err := clustercheck.LoadConfig(filepath.Join(r, filepath.FromSlash(clustercheck.ConfigRelPath)))
	if err != nil {
		fmt.Fprintf(stderr, "cluster tag: %v\n", err)
		return exitProblems
	}
	for _, img := range cfg.Images {
		if img.Name == pos[0] {
			tag, err := clustercheck.Tag(img, gitTreeOf(r, *rev))
			if err != nil {
				fmt.Fprintf(stderr, "cluster tag: %v\n", err)
				return exitProblems
			}
			if *full {
				fmt.Fprintf(stdout, "%s:%s\n", img.Repository, tag)
			} else {
				fmt.Fprintln(stdout, tag)
			}
			return exitOK
		}
	}
	fmt.Fprintf(stderr, "cluster tag: no image %q in %s\n", pos[0], clustercheck.ConfigRelPath)
	return exitProblems
}

// runClusterCheck renders every Application's folder with `kubectl
// kustomize`, validates the result with kubeconform against the schemas of
// the cluster's Kubernetes version, and applies clustercheck's rules (R-065,
// R-069, R-072, R-076). kubectl and kubeconform must be on the PATH
// (.github/scripts/install-cluster-tools.sh). Tags are computed from git at
// --rev, so a local run checks what is committed.
func runClusterCheck(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("cluster check", flag.ContinueOnError)
	fs.SetOutput(stderr)
	root := fs.String("root", "", "repository root (default: found upwards from the working directory)")
	rev := fs.String("rev", "HEAD", "the commit whose image sources are hashed")
	noSchemas := fs.Bool("no-schemas", false, "skip kubeconform (rules only)")
	if _, status, ok := parseInterleaved(fs, args); !ok {
		return status
	}
	r, err := clusterRoot(*root)
	if err != nil {
		fmt.Fprintf(stderr, "cluster check: %v\n", err)
		return exitProblems
	}
	fail := func(err error) int {
		fmt.Fprintf(stderr, "cluster check: %v\n", err)
		return exitProblems
	}
	cfg, err := clustercheck.LoadConfig(filepath.Join(r, filepath.FromSlash(clustercheck.ConfigRelPath)))
	if err != nil {
		return fail(err)
	}
	tags, err := expectedTags(r, *rev, cfg)
	if err != nil {
		return fail(err)
	}

	// The Applications: the root one and every file in apps/.
	appFiles, _ := filepath.Glob(filepath.Join(r, clusterRelDir, "apps", "*.yaml"))
	appFiles = append([]string{filepath.Join(r, clusterRelDir, "bootstrap", "root.yaml")}, appFiles...)
	var objs []clustercheck.Object
	var rendered bytes.Buffer
	paths := map[string]bool{}
	for _, f := range appFiles {
		raw, err := os.ReadFile(f)
		if err != nil {
			return fail(err)
		}
		rel, _ := filepath.Rel(r, f)
		apps, err := clustercheck.ParseManifests(filepath.ToSlash(rel), bytes.NewReader(raw))
		if err != nil {
			return fail(err)
		}
		objs = append(objs, apps...)
		rendered.Write(raw)
		rendered.WriteString("\n---\n")
		for _, a := range apps {
			if a.Kind != "Application" {
				continue
			}
			spec, _ := a.Body["spec"].(map[string]any)
			src, _ := spec["source"].(map[string]any)
			if p, _ := src["path"].(string); p != "" && p != clusterRelDir+"/apps" {
				paths[p] = true
			}
		}
	}
	var sorted []string
	for p := range paths {
		sorted = append(sorted, p)
	}
	sort.Strings(sorted)
	for _, p := range sorted {
		if !strings.HasPrefix(p, clusterRelDir+"/") {
			continue // reported by the rules
		}
		var out, errb bytes.Buffer
		cmd := osexec.Command("kubectl", "kustomize", filepath.Join(r, filepath.FromSlash(p)))
		cmd.Stdout, cmd.Stderr = &out, &errb
		if err := cmd.Run(); err != nil {
			fmt.Fprintf(stderr, "cluster check: %s cannot be rendered: %v\n%s", p, err, errb.String())
			return exitProblems
		}
		got, err := clustercheck.ParseManifests(p, bytes.NewReader(out.Bytes()))
		if err != nil {
			return fail(err)
		}
		objs = append(objs, got...)
		rendered.Write(out.Bytes())
		rendered.WriteString("\n---\n")
	}

	raw, err := os.ReadFile(filepath.Join(r, filepath.FromSlash(cloudflaredRelPath)))
	if err != nil {
		return fail(err)
	}
	var cf struct {
		Ingress []map[string]any `yaml:"ingress"`
	}
	if err := yaml.Unmarshal(raw, &cf); err != nil {
		return fail(fmt.Errorf("%s: %w", cloudflaredRelPath, err))
	}

	problems, usage := clustercheck.Check(cfg, objs, tags, cf.Ingress)
	problems = append(problems, clustercheck.CheckVendor(r)...)

	if !*noSchemas {
		var out bytes.Buffer
		cmd := osexec.Command("kubeconform", "-strict", "-summary", "-ignore-missing-schemas",
			"-kubernetes-version", kubernetesVersionKC, "-")
		cmd.Stdin, cmd.Stdout, cmd.Stderr = &rendered, &out, &out
		err := cmd.Run()
		fmt.Fprint(stdout, out.String())
		if err != nil {
			problems = append(problems, clustercheck.Problem{Where: "kubeconform", What: "the rendered manifests do not validate (above)"})
		}
	}

	system, _ := clustercheck.ParseBytes(cfg.Capacity.SystemAllowance)
	allowed, _ := clustercheck.ParseBytes(cfg.Capacity.MemoryLimitTotal)
	fmt.Fprintf(stdout, "memory limits: %s in workloads + %s system allowance = %s of %s allowed\n",
		clustercheck.FormatBytes(usage.Total), clustercheck.FormatBytes(system),
		clustercheck.FormatBytes(usage.Total+system), clustercheck.FormatBytes(allowed))
	for _, w := range usage.Workloads {
		fmt.Fprintf(stdout, "  %-9s %s\n", clustercheck.FormatBytes(w.Bytes), w.Where)
	}
	if len(problems) > 0 {
		for _, p := range problems {
			fmt.Fprintf(stderr, "cluster check: %s\n", p)
		}
		return exitProblems
	}
	fmt.Fprintln(stdout, "cluster check: no problems")
	return exitOK
}
