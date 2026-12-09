package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"time"

	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
	"github.com/bok1c4/portfolio-workspace/platform/internal/keyrecord"
	"github.com/bok1c4/portfolio-workspace/platform/internal/railwayverify"
)

func init() { register("keys check", runKeysCheck) }

// Where the key record and its schema sit, relative to the repository root.
const (
	recordRelPath       = "platform/keys/record.yaml"
	recordSchemaRelPath = "platform/keys/record.schema.json"
)

// fileHost reads names from a JSON file, a map from service name to a list
// of names: the stand-in host for tests and for a check by hand. It holds
// names only and has nothing to do with values. The real host is Railway's
// (railwayverify.KeyNames, given with --railway-project and
// --railway-environment). No Vercel reader exists: no project of this
// repository targets Vercel.
type fileHost map[string][]string

func (f fileHost) KeyNames(_ context.Context, service string) ([]string, error) {
	names, ok := f[service]
	if !ok {
		return nil, keyrecord.ErrServiceNotFound
	}
	return names, nil
}

func loadFileHost(path string) (fileHost, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, fmt.Errorf("cannot read the host names file: %w", err)
	}
	var m map[string][]string
	if err := json.Unmarshal(raw, &m); err != nil {
		// The error text can quote file content; say only what is wrong.
		return nil, fmt.Errorf("the host names file must be a JSON object mapping a service name to a list of names")
	}
	return fileHost(m), nil
}

// hostFromFlags returns the host to compare with, or nil when none is given:
// the names file when one is given, else Railway when its project and
// environment are given (the key from RAILWAY_API_TOKEN, never printed).
// The second result says whether the host is Railway's.
func hostFromFlags(namesFile, project, environment, api string) (keyrecord.HostNames, bool, error) {
	switch {
	case namesFile != "" && (project != "" || environment != ""):
		return nil, false, fmt.Errorf("give either --host-names or --railway-project and --railway-environment, not both")
	case namesFile != "":
		h, err := loadFileHost(namesFile)
		return h, false, err
	case project == "" && environment == "":
		return nil, false, nil
	case project == "" || environment == "":
		return nil, false, fmt.Errorf("--railway-project and --railway-environment go together")
	}
	token := os.Getenv("RAILWAY_API_TOKEN")
	if token == "" {
		return nil, false, fmt.Errorf("RAILWAY_API_TOKEN is not set")
	}
	return &railwayverify.KeyNames{Client: railwayverify.Client{API: api, Token: token, Project: project, Environment: environment}}, true, nil
}

// runKeysCheck implements `platformctl keys check`: it checks the key record
// (R-039, R-041, and the R-040 tripwire) and, when a host names file is given,
// compares each service's host with its description and the record (R-006,
// R-041). It never sees a key value.
func runKeysCheck(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("keys check", flag.ContinueOnError)
	fs.SetOutput(stderr)
	fs.Usage = func() {
		fmt.Fprintln(stderr, "usage: platformctl keys check [--root DIR] [--record FILE] [--host-names FILE | --railway-project ID --railway-environment ID] [PROJECT ...]")
		fs.PrintDefaults()
	}
	var common commonFlags
	common.register(fs)
	var record, recordSchema, hostNames string
	fs.StringVar(&record, "record", "", "key record (default: "+recordRelPath+" under the root)")
	fs.StringVar(&recordSchema, "record-schema", "", "key record schema (default: "+recordSchemaRelPath+" under the root)")
	fs.StringVar(&hostNames, "host-names", "", "JSON file mapping a service name to the key names its host holds; without it the host comparison is skipped")
	var railwayProject, railwayEnvironment, railwayAPI string
	fs.StringVar(&railwayProject, "railway-project", "", "Railway project id: read the key names from Railway (RAILWAY_API_TOKEN in the environment)")
	fs.StringVar(&railwayEnvironment, "railway-environment", "", "Railway environment id, with --railway-project")
	fs.StringVar(&railwayAPI, "railway-api", railwayverify.DefaultAPI, "Railway's GraphQL API")
	projects, status, ok := parseInterleaved(fs, args)
	if !ok {
		return status
	}
	fail := func(err error) int {
		fmt.Fprintln(stderr, "platformctl keys check:", err)
		return exitUsage
	}
	if err := checkProjectNames(projects); err != nil {
		return fail(err)
	}
	root := common.root
	if root == "" {
		wd, err := os.Getwd()
		if err != nil {
			return fail(err)
		}
		if root, err = description.FindRoot(wd); err != nil {
			return fail(err)
		}
	}
	if record == "" {
		record = filepath.Join(root, filepath.FromSlash(recordRelPath))
	}
	if recordSchema == "" {
		recordSchema = filepath.Join(root, filepath.FromSlash(recordSchemaRelPath))
	}
	schema, err := keyrecord.LoadSchema(recordSchema)
	if err != nil {
		return fail(err)
	}
	raw, err := os.ReadFile(record)
	if err != nil {
		return fail(fmt.Errorf("cannot read the key record: %w", err))
	}
	host, isRailway, err := hostFromFlags(hostNames, railwayProject, railwayEnvironment, railwayAPI)
	if err != nil {
		return fail(err)
	}
	var notReadable []keyrecord.Problem

	var services []keyrecord.Service
	if host != nil {
		root2, c001, err := common.resolve()
		if err != nil {
			return fail(err)
		}
		res, err := description.Check(c001, description.Options{Root: root2, Projects: projects})
		if err != nil {
			return fail(err)
		}
		if n := len(res.Problems); n > 0 {
			fmt.Fprintf(stderr, "platformctl keys check: %d description problem(s) not shown here; run `platformctl validate`\n", n)
		}
		// Only a service whose description lists keys has anything to compare
		// (R-006): its keys are named once the service exists on its host. A
		// service on a host this reader cannot read is reported, never taken
		// as passing.
		for _, l := range res.Descriptions {
			if len(l.Desc.Keys) == 0 {
				continue
			}
			if isRailway && l.Desc.Target != description.TargetRailway {
				notReadable = append(notReadable, keyrecord.Problem{Subject: l.Desc.Service, Rule: "R-006",
					Message: fmt.Sprintf("lists keys on the host %s, which keys check cannot read yet", l.Desc.Target)})
				continue
			}
			services = append(services, keyrecord.Service{Name: l.Desc.Service, Required: l.Desc.Keys})
		}
	}

	rec, problems := schema.Parse(displayPath(root, record), raw)
	if rec != nil {
		problems = append(problems, rec.Check()...)
		if host != nil {
			ctx, cancel := context.WithTimeout(context.Background(), 90*time.Second)
			problems = append(problems, rec.CheckHost(ctx, host, services)...)
			cancel()
			problems = append(problems, notReadable...)
		}
	}
	switch {
	case host == nil:
		fmt.Fprintln(stderr, "platformctl keys check: host comparison skipped: give --railway-project and --railway-environment, or --host-names")
	case len(services) == 0 && len(notReadable) == 0:
		fmt.Fprintln(stderr, "platformctl keys check: no description lists keys, so no host was read")
	}
	if len(problems) > 0 {
		lines := make([]string, 0, len(problems))
		for _, p := range problems {
			lines = append(lines, p.String())
		}
		sort.Strings(lines)
		fmt.Fprintln(stdout, strings.Join(lines, "\n"))
		return exitProblems
	}
	return exitOK
}

func displayPath(root, p string) string {
	abs, err := filepath.Abs(p)
	if err != nil {
		return p
	}
	if r, err := filepath.Rel(root, abs); err == nil && !strings.HasPrefix(r, "..") {
		return filepath.ToSlash(r)
	}
	return filepath.ToSlash(p)
}
