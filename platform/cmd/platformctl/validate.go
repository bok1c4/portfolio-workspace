package main

import (
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"slices"

	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
	"github.com/bok1c4/portfolio-workspace/platform/internal/gatewayconfig"
)

func init() { register("validate", runValidate) }

// runValidate implements `platformctl validate`: it checks project
// descriptions (R-001, R-003, R-027, R-028, R-035, R-050) and prints one line
// per problem. Nothing is deployed; the non-zero exit fails the CI check.
// When platform is checked it also checks config/models.yaml (T-16).
func runValidate(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("validate", flag.ContinueOnError)
	fs.SetOutput(stderr)
	fs.Usage = func() {
		fmt.Fprintln(stderr, "usage: platformctl validate [--root DIR] [--file PATH ...] [PROJECT ...]")
		fs.PrintDefaults()
	}
	var common commonFlags
	common.register(fs)
	var files stringList
	fs.Var(&files, "file", "description file to check as well (repeatable)")
	projects, status, ok := parseInterleaved(fs, args)
	if !ok {
		return status
	}
	if err := checkProjectNames(projects); err != nil {
		fmt.Fprintln(stderr, "platformctl validate:", err)
		return exitUsage
	}
	root, schema, err := common.resolve()
	if err != nil {
		fmt.Fprintln(stderr, "platformctl validate:", err)
		return exitUsage
	}
	res, err := description.Check(schema, description.Options{Root: root, Files: files, Projects: projects})
	if err != nil {
		fmt.Fprintln(stderr, "platformctl validate:", err)
		return exitUsage
	}
	problems := res.Problems
	if checksPlatform(root, projects) {
		problems = append(problems, modelConfigProblems(root)...)
	}
	if len(problems) > 0 {
		printProblems(stdout, problems)
		return exitProblems
	}
	return exitOK
}

// checksPlatform says whether this run checks platform's own files: the
// repository holds platform (platform/platform.yaml) and no PROJECT was
// given, or platform is among them.
func checksPlatform(root string, projects []string) bool {
	if _, err := os.Stat(filepath.Join(root, "platform", "platform.yaml")); err != nil {
		return false
	}
	return len(projects) == 0 || slices.Contains(projects, "platform")
}

// modelConfigProblems checks platform's model configuration (T-16; the
// blocked-list check moved here from T-06): the blocked lists, that every
// model of the map, the fallback and the allowed list is served by a
// provider in use, rates and numbers (R-018, R-044, R-045, R-054). A
// missing or unreadable file is itself a problem, so the check cannot pass
// by the file's absence.
func modelConfigProblems(root string) []description.Problem {
	c, err := gatewayconfig.Load(filepath.Join(root, filepath.FromSlash(gatewayconfig.RelPath)))
	if err != nil {
		return []description.Problem{{Path: gatewayconfig.RelPath, Message: "cannot be read: " + err.Error(), Rule: "R-018"}}
	}
	var out []description.Problem
	for _, p := range gatewayconfig.Check(c) {
		out = append(out, description.Problem{Path: gatewayconfig.RelPath, Message: p.Field + ": " + p.Message, Rule: p.Rule})
	}
	return out
}
