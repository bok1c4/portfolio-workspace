package main

import (
	"context"
	"flag"
	"fmt"
	"io"
	"os"
	"time"

	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
	"github.com/bok1c4/portfolio-workspace/platform/internal/railwayplan"
	"github.com/bok1c4/portfolio-workspace/platform/internal/railwayverify"
)

func init() { register("railway verify", runRailwayVerify) }

// runRailwayVerify implements `platformctl railway verify`: it reads every
// service, volume, deploy trigger and the usage limits of the Railway
// project through Railway's API and compares them with the plan built from
// the descriptions (R-026, R-027, R-031, R-052; design "Railway rules";
// T-18). The key comes from RAILWAY_API_TOKEN and is never printed. It
// cannot run on a deploy's own commit (Railway waits for every check); it
// runs in the daily workflow and by hand.
//
// Exit status: 0 everything matches; 1 a difference, or the reading could
// not be made; 2 usage error.
func runRailwayVerify(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("railway verify", flag.ContinueOnError)
	fs.SetOutput(stderr)
	var common commonFlags
	common.register(fs)
	project := fs.String("project", "", "the Railway project id")
	environment := fs.String("environment", "", "the Railway environment id")
	api := fs.String("api", railwayverify.DefaultAPI, "Railway's GraphQL API")
	fs.Usage = func() {
		fmt.Fprintln(stderr, "usage: platformctl railway verify --project ID --environment ID [--root DIR] [--api URL]")
		fmt.Fprintln(stderr, "reads RAILWAY_API_TOKEN from the environment")
		fs.PrintDefaults()
	}
	rest, status, ok := parseInterleaved(fs, args)
	if !ok {
		return status
	}
	if len(rest) > 0 || *project == "" || *environment == "" {
		fs.Usage()
		return exitUsage
	}
	token := os.Getenv("RAILWAY_API_TOKEN")
	if token == "" {
		fmt.Fprintln(stderr, "platformctl railway verify: RAILWAY_API_TOKEN is not set")
		return exitUsage
	}
	root, schema, err := common.resolve()
	if err != nil {
		fmt.Fprintln(stderr, "platformctl railway verify:", err)
		return exitUsage
	}
	res, err := description.Check(schema, description.Options{Root: root})
	if err != nil {
		fmt.Fprintln(stderr, "platformctl railway verify:", err)
		return exitUsage
	}
	if len(res.Problems) > 0 {
		fmt.Fprintln(stdout, "the descriptions fail validation, so there is no plan to compare with:")
		printProblems(stdout, res.Problems)
		return exitProblems
	}
	plans := railwayplan.Build(res.Descriptions)

	ctx, cancel := context.WithTimeout(context.Background(), 90*time.Second)
	defer cancel()
	acc, err := railwayverify.Client{API: *api, Token: token, Project: *project, Environment: *environment}.Read(ctx)
	if err != nil {
		fmt.Fprintf(stdout, "railway: %v (R-026)\n", err)
		return exitProblems
	}
	r := railwayverify.Compare(plans, acc)
	fmt.Fprintf(stdout, "read %d service(s), %d volume(s), %d deploy trigger(s) and the usage limits\n",
		len(acc.Services), acc.Volumes, len(acc.Triggers))
	for _, n := range r.NotCreated {
		fmt.Fprintf(stdout, "not created on Railway yet: %s\n", n)
	}
	for _, p := range r.Problems {
		fmt.Fprintln(stdout, p.String())
	}
	if len(r.Problems) > 0 {
		return exitProblems
	}
	fmt.Fprintln(stdout, "every service on Railway matches its plan")
	return exitOK
}
