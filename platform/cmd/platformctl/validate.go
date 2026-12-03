package main

import (
	"flag"
	"fmt"
	"io"

	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
)

func init() { register("validate", runValidate) }

// runValidate implements `platformctl validate`: it checks project
// descriptions (R-001, R-003, R-027, R-028, R-035, R-050) and prints one line
// per problem. Nothing is deployed; the non-zero exit fails the CI check.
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
	if len(res.Problems) > 0 {
		printProblems(stdout, res.Problems)
		return exitProblems
	}
	return exitOK
}
