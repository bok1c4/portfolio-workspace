package main

import (
	"context"
	"flag"
	"fmt"
	"io"
	"net/url"
	"os"
	"time"

	"github.com/bok1c4/portfolio-workspace/platform/internal/railwayverify"
)

func init() { register("railway sleep-test", runRailwaySleepTest) }

// runRailwaySleepTest implements `platformctl railway sleep-test`: R-026's
// second criterion on a deployed service. It sends the service one request,
// then reads through Railway's API, once a minute, whether the service's
// newest deployment is `SLEEPING`, for at most 12 minutes; once it sleeps it
// sends a second request and prints how long the wake took (design, "Sleep
// check"; T-18). Nothing else may call the service meanwhile, or it stays
// awake. The key comes from RAILWAY_API_TOKEN and is never printed.
//
// Exit status: 0 asleep within the limit; 1 still awake, or the test could
// not be carried out; 2 usage error.
func runRailwaySleepTest(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("railway sleep-test", flag.ContinueOnError)
	fs.SetOutput(stderr)
	project := fs.String("project", "", "the Railway project id")
	environment := fs.String("environment", "", "the Railway environment id")
	service := fs.String("service", "", "the service's name on Railway")
	address := fs.String("url", "", "an https address of the service that answers 200")
	limit := fs.Duration("limit", 12*time.Minute, "how long the service may take to fall asleep")
	every := fs.Duration("every", time.Minute, "how often Railway is asked")
	api := fs.String("api", railwayverify.DefaultAPI, "Railway's GraphQL API")
	fs.Usage = func() {
		fmt.Fprintln(stderr, "usage: platformctl railway sleep-test --project ID --environment ID --service NAME --url URL [--limit 12m] [--every 1m]")
		fmt.Fprintln(stderr, "reads RAILWAY_API_TOKEN from the environment")
		fs.PrintDefaults()
	}
	rest, status, ok := parseInterleaved(fs, args)
	if !ok {
		return status
	}
	u, err := url.Parse(*address)
	if len(rest) > 0 || *project == "" || *environment == "" || *service == "" || err != nil ||
		(u.Scheme != "https" && u.Scheme != "http") || u.Host == "" || *limit <= 0 || *every <= 0 {
		fs.Usage()
		return exitUsage
	}
	token := os.Getenv("RAILWAY_API_TOKEN")
	if token == "" {
		fmt.Fprintln(stderr, "platformctl railway sleep-test: RAILWAY_API_TOKEN is not set")
		return exitUsage
	}
	ctx, cancel := context.WithTimeout(context.Background(), *limit+5*time.Minute)
	defer cancel()
	test := railwayverify.SleepTest{
		Client:  railwayverify.Client{API: *api, Token: token, Project: *project, Environment: *environment},
		Service: *service, URL: *address, Limit: *limit, Every: *every,
		Sleep: railwayverify.SleepFor, Now: time.Now,
	}
	fmt.Fprintf(stdout, "%s: one request sent at %s; waiting up to %s for it to sleep\n", *service, time.Now().UTC().Format(time.RFC3339), *limit)
	r, err := test.Run(ctx)
	if err != nil {
		fmt.Fprintf(stdout, "%s: the sleep test could not be carried out: %v (R-026)\n", *service, err)
		return exitProblems
	}
	if !r.Asleep {
		fmt.Fprintf(stdout, "%s: still %s after %s with no request: it does not sleep when idle (R-026)\n", *service, r.Status, *limit)
		return exitProblems
	}
	fmt.Fprintf(stdout, "%s: asleep %s after the request (read once every %s)\n", *service, r.AfterIt.Round(time.Second), *every)
	fmt.Fprintf(stdout, "%s: woken by a second request, answered in %s\n", *service, r.Wake.Round(10*time.Millisecond))
	return exitOK
}
