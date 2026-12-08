// Package description reads and checks project descriptions (platform.yaml,
// contract C-001). The shape of a description is checked against the contract's
// JSON Schema, which is loaded, never copied into Go; the rules that depend on
// the target or on other descriptions (R-003, R-027, R-028, R-035, R-050) are
// checked here, each with a message that names the rule.
//
// Nothing in this package deploys anything, reads os.Args or exits the
// process. A deploy is stopped by the caller failing a CI check on the
// problems returned (ADR-0004).
package description

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"github.com/santhosh-tekuri/jsonschema/v6"
	"github.com/santhosh-tekuri/jsonschema/v6/kind"
	"gopkg.in/yaml.v3"
)

// FileName is the name of a project's description inside its folder.
const FileName = "platform.yaml"

// SchemaRelPath is where the C-001 schema sits, relative to the repository root.
const SchemaRelPath = "platform/contracts/c-001-project-description.schema.json"

// MaxRailwayMemoryMB is the ceiling of R-035: the budgets of all Railway
// descriptions together, in MB (0.5 GB).
const MaxRailwayMemoryMB = 512

// Targets as written in a description.
const (
	TargetRailway = "railway"
	TargetVercel  = "vercel"
	// TargetNone is a project that is tested and evaluated and never
	// deployed (R-003 as amended by S-15; D-063).
	TargetNone = "none"
)

// Problem is one thing wrong with a description.
type Problem struct {
	// Path is the file the problem is about, as shown to the user.
	Path string
	// Message says what is wrong and names the rule or field.
	Message string
	// Rule is the requirement the check serves, for example "R-050".
	Rule string
}

// String formats the problem as "<path>: <message> (<R-NNN>)".
func (p Problem) String() string {
	return fmt.Sprintf("%s: %s (%s)", p.Path, p.Message, p.Rule)
}

// Description is a parsed platform.yaml. It is only built from a document
// that passed the schema.
type Description struct {
	SchemaVersion  int      `json:"schema_version"`
	Project        string   `json:"project"`
	Service        string   `json:"service"`
	Target         string   `json:"target"`
	Tests          string   `json:"tests"`
	Evals          string   `json:"evals"`
	Release        string   `json:"release"`
	MemoryBudgetMB *int     `json:"memory_budget_mb"`
	Keys           []string `json:"keys"`
	AlwaysOn       bool     `json:"always_on"`
	Volumes        []string `json:"volumes"`
	Database       bool     `json:"database"`
	BuildPaths     []string `json:"build_paths"`
}

// DockerfileName is the Dockerfile a description with `build_paths` is built
// from, in its project's folder (ADR-0009).
const DockerfileName = "Dockerfile"

// Schema is the compiled C-001 schema.
type Schema struct {
	compiled *jsonschema.Schema
}

// LoadSchema reads and compiles the schema file at path.
func LoadSchema(path string) (*Schema, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, fmt.Errorf("cannot read the C-001 schema: %w", err)
	}
	return NewSchema(raw)
}

// NewSchema compiles a JSON Schema document (draft 2020-12).
func NewSchema(doc []byte) (*Schema, error) {
	data, err := jsonschema.UnmarshalJSON(bytes.NewReader(doc))
	if err != nil {
		return nil, fmt.Errorf("the C-001 schema is not valid JSON: %w", err)
	}
	id := "schema.json"
	if m, ok := data.(map[string]any); ok {
		if s, ok := m["$id"].(string); ok && s != "" {
			id = s
		}
	}
	c := jsonschema.NewCompiler()
	if err := c.AddResource(id, data); err != nil {
		return nil, fmt.Errorf("cannot use the C-001 schema: %w", err)
	}
	compiled, err := c.Compile(id)
	if err != nil {
		return nil, fmt.Errorf("cannot compile the C-001 schema: %w", err)
	}
	return &Schema{compiled: compiled}, nil
}

// Parse checks data (the text of a description) against the schema. It
// returns the description when the shape is right, and otherwise the problems,
// each naming the field. path is only used in the problems.
func (s *Schema) Parse(path string, data []byte) (*Description, []Problem) {
	fail := func(msg, rule string) (*Description, []Problem) {
		return nil, []Problem{{Path: path, Message: msg, Rule: rule}}
	}
	var doc any
	if err := yaml.Unmarshal(data, &doc); err != nil {
		return fail("description is not valid YAML: "+firstLine(err.Error()), "R-001")
	}
	m, ok := doc.(map[string]any)
	if !ok {
		return fail("description is empty or not a mapping", "R-001")
	}
	asJSON, err := json.Marshal(m)
	if err != nil {
		return fail("description cannot be read as data: "+firstLine(err.Error()), "R-001")
	}
	instance, err := jsonschema.UnmarshalJSON(bytes.NewReader(asJSON))
	if err != nil {
		return fail("description cannot be read as data: "+firstLine(err.Error()), "R-001")
	}
	if err := s.compiled.Validate(instance); err != nil {
		var verr *jsonschema.ValidationError
		if errors.As(err, &verr) {
			return nil, schemaProblems(path, verr)
		}
		return fail("description failed the schema: "+firstLine(err.Error()), "R-001")
	}
	var d Description
	if err := json.Unmarshal(asJSON, &d); err != nil {
		return fail("description cannot be read: "+firstLine(err.Error()), "R-001")
	}
	return &d, nil
}

func firstLine(s string) string {
	if i := strings.IndexByte(s, '\n'); i >= 0 {
		return s[:i]
	}
	return s
}

// schemaProblems turns the schema's errors into one Problem each. An enum
// failure at /target is the unsupported-target report of R-003.
func schemaProblems(path string, verr *jsonschema.ValidationError) []Problem {
	var out []Problem
	seen := map[string]bool{}
	add := func(msg, rule string) {
		if !seen[msg] {
			seen[msg] = true
			out = append(out, Problem{Path: path, Message: msg, Rule: rule})
		}
	}
	for _, u := range verr.BasicOutput().Errors {
		if u.Error == nil {
			continue
		}
		field := strings.TrimPrefix(u.InstanceLocation, "/")
		switch k := u.Error.Kind.(type) {
		case *kind.Group, *kind.Schema, *kind.Reference:
			continue
		case *kind.Enum:
			if u.InstanceLocation == "/target" {
				var want []string
				for _, w := range k.Want {
					want = append(want, fmt.Sprint(w))
				}
				add(fmt.Sprintf("target `%v` is unsupported; supported targets: %s", k.Got, strings.Join(want, ", ")), "R-003")
				continue
			}
			add(fmt.Sprintf("field `%s`: %s", field, u.Error.String()), "R-001")
		case *kind.Required:
			for _, name := range k.Missing {
				add(fmt.Sprintf("required field `%s` is missing", joinField(field, name)), "R-001")
			}
		case *kind.AdditionalProperties:
			for _, name := range k.Properties {
				add(fmt.Sprintf("unknown field `%s` is not allowed", joinField(field, name)), "R-001")
			}
		default:
			if field == "" {
				add(u.Error.String(), "R-001")
			} else {
				add(fmt.Sprintf("field `%s`: %s", field, u.Error.String()), "R-001")
			}
		}
	}
	if len(out) == 0 {
		add("description does not match the C-001 schema", "R-001")
	}
	return out
}

func joinField(parent, name string) string {
	if parent == "" {
		return name
	}
	return parent + "/" + name
}

// CheckRules applies the rules that depend on the target (R-003, R-027,
// R-028, R-050) to a description that passed the schema. Every broken rule is
// reported, not only the first.
func CheckRules(path string, d *Description) []Problem {
	var out []Problem
	add := func(rule, msg string) {
		out = append(out, Problem{Path: path, Message: msg, Rule: rule})
	}
	switch d.Target {
	case TargetRailway:
		if d.AlwaysOn {
			add("R-050", "always_on: true is refused on Railway: no always-on service on Railway, a Railway service must sleep when idle")
		}
		if len(d.Volumes) > 0 {
			add("R-027", "volumes is refused on Railway: nothing stateful on Railway, no stored volume")
		}
		if d.Database {
			add("R-027", "database: true is refused on Railway: nothing stateful on Railway, no database")
		}
		if d.MemoryBudgetMB == nil {
			add("R-028", "memory_budget_mb is missing: every Railway service states a memory budget")
		}
		for _, p := range d.BuildPaths {
			for _, part := range strings.Split(p, "/") {
				if part == "." || part == ".." {
					add("R-001", fmt.Sprintf("build_paths entry %q leaves the repository or names it twice: no `.` or `..` parts (ADR-0009)", p))
					break
				}
			}
		}
	case TargetVercel:
		if d.AlwaysOn {
			add("R-003", "always_on: true is not applicable to Vercel")
		}
		if len(d.Volumes) > 0 {
			add("R-003", "volumes is not applicable to Vercel")
		}
		if d.Database {
			add("R-003", "database: true is not applicable to Vercel")
		}
		if len(d.BuildPaths) > 0 {
			add("R-003", "build_paths is not applicable to Vercel (ADR-0009)")
		}
		if d.Release != "" {
			add("R-083", "release is not applicable to Vercel: the release job runs before a Railway version serves (ADR-0010)")
		}
		// memory_budget_mb is accepted and ignored on Vercel (S-5).
	case TargetNone:
		// Nothing is deployed, so nothing a deployed service asks for has a
		// meaning; each is refused rather than ignored, so that a
		// description cannot ask for something it will not get (S-15).
		if d.AlwaysOn {
			add("R-003", "always_on: true is not applicable to a project with target none, which deploys nothing")
		}
		if len(d.Volumes) > 0 {
			add("R-003", "volumes is not applicable to a project with target none, which deploys nothing")
		}
		if d.Database {
			add("R-003", "database: true is not applicable to a project with target none, which deploys nothing")
		}
		if d.MemoryBudgetMB != nil {
			add("R-003", "memory_budget_mb is not applicable to a project with target none, which deploys nothing")
		}
		if len(d.Keys) > 0 {
			add("R-003", "keys is not applicable to a project with target none: no service of it runs on a host")
		}
		if len(d.BuildPaths) > 0 {
			add("R-003", "build_paths is not applicable to a project with target none, which deploys nothing")
		}
		if d.Release != "" {
			add("R-083", "release is not applicable to a project with target none, which deploys nothing (ADR-0010)")
		}
	}
	return out
}

// Options say what Check looks at.
type Options struct {
	// Root is the repository root; every <folder>/platform.yaml directly
	// under it is discovered.
	Root string
	// Files are descriptions named explicitly. Their project is not compared
	// with their folder.
	Files []string
	// Projects, when not empty, limits the report to these projects. The
	// memory sum still covers every description.
	Projects []string
}

// Loaded is a description that passed the schema and is part of the report.
type Loaded struct {
	// Path is the file as shown to the user.
	Path string
	// Folder is the name of the folder it was discovered in, "" for a --file.
	Folder string
	Desc   *Description
}

// Result is what Check found.
type Result struct {
	// Problems are sorted, one per line to print. Empty means the check passed.
	Problems []Problem
	// Descriptions are the reported-on descriptions that passed the schema,
	// sorted by project then path. When Problems is empty these are all valid.
	Descriptions []Loaded
}

type item struct {
	display    string
	abs        string
	folder     string // "" for an explicit file
	discovered bool
	reported   bool
	desc       *Description
	problems   []Problem
}

// Check discovers, parses and checks descriptions as `platformctl validate`
// does. The error is for failures that are not about a description (an
// unreadable root).
func Check(s *Schema, o Options) (Result, error) {
	if o.Root == "" {
		return Result{}, errors.New("no repository root")
	}
	root, err := filepath.Abs(o.Root)
	if err != nil {
		return Result{}, err
	}
	filter := map[string]bool{}
	for _, p := range o.Projects {
		filter[p] = true
	}
	show := func(abs, given string) string {
		if rel, err := filepath.Rel(root, abs); err == nil && rel != "." && !strings.HasPrefix(rel, "..") {
			return filepath.ToSlash(rel)
		}
		return filepath.ToSlash(given)
	}

	entries, err := os.ReadDir(root)
	if err != nil {
		return Result{}, fmt.Errorf("cannot read the repository root: %w", err)
	}
	var items []*item
	byAbs := map[string]*item{}
	discoveredFolders := map[string]bool{}
	for _, e := range entries {
		name := e.Name()
		if strings.HasPrefix(name, ".") {
			continue
		}
		abs := filepath.Join(root, name, FileName)
		if st, err := os.Stat(filepath.Join(root, name)); err != nil || !st.IsDir() {
			continue
		}
		if _, err := os.Lstat(abs); err != nil {
			continue
		}
		discoveredFolders[name] = true
		it := &item{display: show(abs, abs), abs: abs, folder: name, discovered: true,
			reported: len(filter) == 0 || filter[name]}
		items = append(items, it)
		byAbs[abs] = it
	}
	for _, f := range o.Files {
		abs, err := filepath.Abs(f)
		if err != nil {
			return Result{}, err
		}
		if it, ok := byAbs[abs]; ok {
			it.reported = true // named explicitly, so reported even when filtered out
			continue
		}
		it := &item{display: show(abs, f), abs: abs, reported: true}
		items = append(items, it)
		byAbs[abs] = it
	}

	var problems []Problem
	for p := range filter {
		if !discoveredFolders[p] {
			abs := filepath.Join(root, p, FileName)
			problems = append(problems, Problem{Path: show(abs, abs), Message: "description is missing", Rule: "R-001"})
		}
	}

	for _, it := range items {
		raw, err := os.ReadFile(it.abs)
		if err != nil {
			msg := "cannot read the description: " + firstLine(err.Error())
			if errors.Is(err, fs.ErrNotExist) {
				msg = "description is missing"
			}
			it.problems = append(it.problems, Problem{Path: it.display, Message: msg, Rule: "R-001"})
			continue
		}
		d, ps := s.Parse(it.display, raw)
		it.problems = append(it.problems, ps...)
		if d == nil {
			continue
		}
		it.desc = d
		if it.discovered && d.Project != it.folder {
			it.problems = append(it.problems, Problem{Path: it.display, Rule: "R-001",
				Message: fmt.Sprintf("project `%s` must equal its folder name `%s`", d.Project, it.folder)})
		}
		it.problems = append(it.problems, CheckRules(it.display, d)...)
		it.problems = append(it.problems, checkBuildPaths(root, it.display, d)...)
	}

	// R-035: the sum covers every Railway description that can be read.
	type budget struct {
		project string
		mb      int
	}
	var budgets []budget
	sum := 0
	reportedRailway := false
	for _, it := range items {
		if it.desc == nil || it.desc.Target != TargetRailway {
			continue
		}
		if it.reported {
			reportedRailway = true
		}
		if it.desc.MemoryBudgetMB != nil {
			budgets = append(budgets, budget{it.desc.Project, *it.desc.MemoryBudgetMB})
			sum += *it.desc.MemoryBudgetMB
		}
	}
	if sum > MaxRailwayMemoryMB && reportedRailway {
		sort.Slice(budgets, func(i, j int) bool { return budgets[i].project < budgets[j].project })
		var parts []string
		for _, b := range budgets {
			parts = append(parts, fmt.Sprintf("%s %d MB", b.project, b.mb))
		}
		problems = append(problems, Problem{Path: ".", Rule: "R-035",
			Message: fmt.Sprintf("Railway memory budgets add up to %d MB, more than the %d MB allowed: %s",
				sum, MaxRailwayMemoryMB, strings.Join(parts, ", "))})
	}

	var res Result
	for _, it := range items {
		if !it.reported {
			continue
		}
		problems = append(problems, it.problems...)
		if it.desc != nil {
			res.Descriptions = append(res.Descriptions, Loaded{Path: it.display, Folder: it.folder, Desc: it.desc})
		}
	}
	sort.SliceStable(problems, func(i, j int) bool { return problems[i].String() < problems[j].String() })
	res.Problems = problems
	sort.SliceStable(res.Descriptions, func(i, j int) bool {
		a, b := res.Descriptions[i], res.Descriptions[j]
		if a.Desc.Project != b.Desc.Project {
			return a.Desc.Project < b.Desc.Project
		}
		return a.Path < b.Path
	})
	return res, nil
}

// checkBuildPaths checks, for a Railway description with `build_paths`, that
// each path and the project's Dockerfile exist in the repository (R-001,
// ADR-0009). A path ending in `/**` names the folder before it.
func checkBuildPaths(root, path string, d *Description) []Problem {
	if d.Target != TargetRailway || len(d.BuildPaths) == 0 {
		return nil
	}
	var out []Problem
	for _, p := range d.BuildPaths {
		rel := strings.TrimSuffix(p, "/**")
		if strings.Contains(rel, "..") {
			continue // reported by CheckRules
		}
		if _, err := os.Stat(filepath.Join(root, filepath.FromSlash(rel))); err != nil {
			out = append(out, Problem{Path: path, Rule: "R-001",
				Message: fmt.Sprintf("build_paths entry %q names nothing in the repository", p)})
		}
	}
	dockerfile := d.Project + "/" + DockerfileName
	if _, err := os.Stat(filepath.Join(root, d.Project, DockerfileName)); err != nil {
		out = append(out, Problem{Path: path, Rule: "R-001",
			Message: fmt.Sprintf("build_paths is set but %s does not exist: the image is built from it (ADR-0009)", dockerfile)})
	}
	return out
}

// FindRoot walks up from start to the nearest folder that holds .git (a
// folder, or a file as in a git worktree) and returns it.
func FindRoot(start string) (string, error) {
	dir, err := filepath.Abs(start)
	if err != nil {
		return "", err
	}
	for {
		if _, err := os.Lstat(filepath.Join(dir, ".git")); err == nil {
			return dir, nil
		}
		parent := filepath.Dir(dir)
		if parent == dir {
			return "", fmt.Errorf("no repository root (a folder holding .git) at or above %s; pass --root", start)
		}
		dir = parent
	}
}
