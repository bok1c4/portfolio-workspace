package main

import (
	"errors"
	"flag"
	"fmt"
	"io"
	osexec "os/exec"
	"path/filepath"

	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
)

func init() {
	register("run tests", func(a []string, o, e io.Writer) int { return runProjectCommand("tests", a, o, e) })
	register("run evals", func(a []string, o, e io.Writer) int { return runProjectCommand("evals", a, o, e) })
	register("run release", func(a []string, o, e io.Writer) int { return runProjectCommand("release", a, o, e) })
}

// runProjectCommand implements `platformctl run tests|evals|release PROJECT`: it runs
// the command the project's description gives, with `sh -c` in the project's
// folder, streams its output and exits with its status (R-004, R-005). The
// gate reads nothing but that status (OQ-023). A project with no eval set has
// nothing to run and does not block (R-005, D-018). A project with no
// release command is refused by `run release`: the release job and its hand
// start run only for a project that names one (R-083, ADR-0010).
func runProjectCommand(what string, args []string, stdout, stderr io.Writer) int {
	name := "run " + what
	fs := flag.NewFlagSet(name, flag.ContinueOnError)
	fs.SetOutput(stderr)
	fs.Usage = func() {
		fmt.Fprintf(stderr, "usage: platformctl %s PROJECT [--root DIR] [--has-command]\n", name)
		fs.PrintDefaults()
	}
	var common commonFlags
	common.register(fs)
	// --has-command runs nothing: it prints `true` or `false`, whether the
	// description names the command. The gate asks it before it installs
	// anything or hands over a key for a project with no eval set.
	hasOnly := fs.Bool("has-command", false, "print whether the description names the command, and run nothing")
	projects, status, ok := parseInterleaved(fs, args)
	if !ok {
		return status
	}
	if len(projects) != 1 {
		fmt.Fprintf(stderr, "platformctl %s: exactly one PROJECT is required\n", name)
		return exitUsage
	}
	if err := checkProjectNames(projects); err != nil {
		fmt.Fprintf(stderr, "platformctl %s: %v\n", name, err)
		return exitUsage
	}
	root, schema, err := common.resolve()
	if err != nil {
		fmt.Fprintf(stderr, "platformctl %s: %v\n", name, err)
		return exitUsage
	}
	res, err := description.Check(schema, description.Options{Root: root, Projects: projects})
	if err != nil {
		fmt.Fprintf(stderr, "platformctl %s: %v\n", name, err)
		return exitUsage
	}
	if len(res.Problems) > 0 {
		printProblems(stdout, res.Problems)
		return exitProblems
	}
	if len(res.Descriptions) != 1 {
		fmt.Fprintf(stdout, "%s/%s: description is missing (R-001)\n", projects[0], description.FileName)
		return exitProblems
	}
	d := res.Descriptions[0].Desc
	command := d.Tests
	switch what {
	case "evals":
		command = d.Evals
	case "release":
		command = d.Release
	}
	if *hasOnly {
		fmt.Fprintln(stdout, command != "")
		return exitOK
	}
	if what == "evals" {
		if command == "" {
			fmt.Fprintf(stdout, "%s has no eval set; nothing to run (R-005)\n", d.Project)
			return exitOK
		}
	}
	if what == "release" && command == "" {
		fmt.Fprintf(stdout, "%s/%s: names no release command; nothing is run (R-083)\n", d.Project, description.FileName)
		return exitProblems
	}
	abs, err := filepath.Abs(root)
	if err != nil {
		fmt.Fprintf(stderr, "platformctl %s: %v\n", name, err)
		return exitUsage
	}
	cmd := osexec.Command("sh", "-c", command)
	cmd.Dir = filepath.Join(abs, projects[0])
	cmd.Stdout, cmd.Stderr = stdout, stderr
	if err := cmd.Run(); err != nil {
		var exit *osexec.ExitError
		if errors.As(err, &exit) {
			if code := exit.ExitCode(); code > 0 {
				return code
			}
			fmt.Fprintf(stderr, "platformctl %s: the command ended without an exit status (%v)\n", name, exit)
			return exitProblems
		}
		fmt.Fprintf(stderr, "platformctl %s: cannot run the command: %v\n", name, err)
		return exitUsage
	}
	return exitOK
}
