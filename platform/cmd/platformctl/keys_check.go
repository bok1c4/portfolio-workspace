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

	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
	"github.com/bok1c4/portfolio-workspace/platform/internal/keyrecord"
)

func init() { register("keys check", runKeysCheck) }

// Where the key record and its schema sit, relative to the repository root.
const (
	recordRelPath       = "platform/keys/record.yaml"
	recordSchemaRelPath = "platform/keys/record.schema.json"
)

// fileHost is the one HostNames implementation of this task: a fake that
// reads names from a JSON file, a map from service name to a list of names.
// It holds names only and has nothing to do with values.
//
// Extension point (design task T-03): the real Railway and Vercel readers are
// not written, because what their APIs expose is unconfirmed. When they
// exist, hostFromFlags returns one of them when no --host-names is given.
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

// hostFromFlags returns the host to compare with, or nil when none is given.
func hostFromFlags(namesFile string) (keyrecord.HostNames, error) {
	if namesFile == "" {
		return nil, nil // no real host reader exists yet (T-03)
	}
	return loadFileHost(namesFile)
}

// runKeysCheck implements `platformctl keys check`: it checks the key record
// (R-039, R-041, and the R-040 tripwire) and, when a host names file is given,
// compares each service's host with its description and the record (R-006,
// R-041). It never sees a key value.
func runKeysCheck(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("keys check", flag.ContinueOnError)
	fs.SetOutput(stderr)
	fs.Usage = func() {
		fmt.Fprintln(stderr, "usage: platformctl keys check [--root DIR] [--record FILE] [--host-names FILE] [PROJECT ...]")
		fs.PrintDefaults()
	}
	var common commonFlags
	common.register(fs)
	var record, recordSchema, hostNames string
	fs.StringVar(&record, "record", "", "key record (default: "+recordRelPath+" under the root)")
	fs.StringVar(&recordSchema, "record-schema", "", "key record schema (default: "+recordSchemaRelPath+" under the root)")
	fs.StringVar(&hostNames, "host-names", "", "JSON file mapping a service name to the key names its host holds; without it the host comparison is skipped")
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
	host, err := hostFromFlags(hostNames)
	if err != nil {
		return fail(err)
	}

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
		for _, l := range res.Descriptions {
			services = append(services, keyrecord.Service{Name: l.Desc.Service, Required: l.Desc.Keys})
		}
	}

	rec, problems := schema.Parse(displayPath(root, record), raw)
	if rec != nil {
		problems = append(problems, rec.Check()...)
		if host != nil {
			problems = append(problems, rec.CheckHost(context.Background(), host, services)...)
		}
	}
	if host == nil {
		fmt.Fprintln(stderr, "platformctl keys check: host comparison skipped: no --host-names given, and no Railway or Vercel reader exists yet (design task T-03)")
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
