package main

import (
	"flag"
	"fmt"
	"io"

	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
	"github.com/bok1c4/portfolio-workspace/platform/internal/railwayplan"
)

func init() { register("railway plan", runRailwayPlan) }

// runRailwayPlan implements `platformctl railway plan`: the settings the
// owner types into Railway by hand (R-026, design "Railway rules"). It
// refuses to print a plan while any description fails validation.
func runRailwayPlan(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("railway plan", flag.ContinueOnError)
	fs.SetOutput(stderr)
	fs.Usage = func() {
		fmt.Fprintln(stderr, "usage: platformctl railway plan [--root DIR] [--json] [PROJECT ...]")
		fs.PrintDefaults()
	}
	var common commonFlags
	common.register(fs)
	asJSON := fs.Bool("json", false, "print the plan as JSON")
	projects, status, ok := parseInterleaved(fs, args)
	if !ok {
		return status
	}
	if err := checkProjectNames(projects); err != nil {
		fmt.Fprintln(stderr, "platformctl railway plan:", err)
		return exitUsage
	}
	root, schema, err := common.resolve()
	if err != nil {
		fmt.Fprintln(stderr, "platformctl railway plan:", err)
		return exitUsage
	}
	res, err := description.Check(schema, description.Options{Root: root, Projects: projects})
	if err != nil {
		fmt.Fprintln(stderr, "platformctl railway plan:", err)
		return exitUsage
	}
	if len(res.Problems) > 0 {
		fmt.Fprintln(stderr, "platformctl railway plan: no plan printed, the descriptions fail validation:")
		printProblems(stderr, res.Problems)
		return exitProblems
	}
	plans := railwayplan.Build(res.Descriptions)
	if *asJSON {
		raw, err := railwayplan.JSON(plans)
		if err != nil {
			fmt.Fprintln(stderr, "platformctl railway plan:", err)
			return exitProblems
		}
		stdout.Write(raw)
		return exitOK
	}
	fmt.Fprint(stdout, railwayplan.Text(plans))
	return exitOK
}
