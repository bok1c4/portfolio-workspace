package main

import (
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"

	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
)

// stringList is a flag that may be given several times.
type stringList []string

func (l *stringList) String() string     { return strings.Join(*l, ",") }
func (l *stringList) Set(v string) error { *l = append(*l, v); return nil }

// parseInterleaved parses flags and positional arguments in any order, which
// the standard flag package does not do by itself. It returns the positional
// arguments, or a non-zero exit status (0 with ok false for -h).
func parseInterleaved(fs *flag.FlagSet, args []string) (positional []string, status int, ok bool) {
	for {
		if err := fs.Parse(args); err != nil {
			if errors.Is(err, flag.ErrHelp) {
				return nil, exitOK, false
			}
			return nil, exitUsage, false
		}
		rest := fs.Args()
		if len(rest) == 0 {
			return positional, 0, true
		}
		if rest[0] == "--" {
			return append(positional, rest[1:]...), 0, true
		}
		positional = append(positional, rest[0])
		args = rest[1:]
	}
}

// commonFlags are the flags shared by the commands that read descriptions.
type commonFlags struct {
	root   string
	schema string
}

func (c *commonFlags) register(fs *flag.FlagSet) {
	fs.StringVar(&c.root, "root", "", "repository root (default: the folder holding .git, found upwards from the working directory)")
	fs.StringVar(&c.schema, "schema", "", "C-001 schema file (default: "+description.SchemaRelPath+" under the root)")
}

// resolve returns the root and the compiled schema.
func (c *commonFlags) resolve() (string, *description.Schema, error) {
	root := c.root
	if root == "" {
		wd, err := os.Getwd()
		if err != nil {
			return "", nil, err
		}
		if root, err = description.FindRoot(wd); err != nil {
			return "", nil, err
		}
	}
	schemaPath := c.schema
	if schemaPath == "" {
		schemaPath = filepath.Join(root, filepath.FromSlash(description.SchemaRelPath))
	}
	s, err := description.LoadSchema(schemaPath)
	if err != nil {
		return "", nil, err
	}
	return root, s, nil
}

// checkProjectNames refuses a PROJECT argument that is not a plain folder name.
func checkProjectNames(names []string) error {
	for _, n := range names {
		if n == "" || n == "." || n == ".." || strings.ContainsAny(n, `/\`) {
			return fmt.Errorf("%q is not a project name (a folder directly under the root)", n)
		}
	}
	return nil
}

func printProblems(w io.Writer, ps []description.Problem) {
	for _, p := range ps {
		fmt.Fprintln(w, p.String())
	}
}
