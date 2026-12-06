package main

import (
	"context"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"time"

	"github.com/bok1c4/portfolio-workspace/platform/internal/neonusage"
)

func init() { register("database usage", runDatabaseUsage) }

// runDatabaseUsage implements `platformctl database usage --project ID`: it
// reads, through Neon's API and without connecting to the database, how
// much of the month's compute-hours and storage the project has used, and
// exits 1 when the month's pace or use calls for a warning (R-061; C011-15;
// task T-30). The API key comes from NEON_API_KEY and is never printed.
//
// Exit status: 0 within every limit and pace; 1 a warning, or the reading
// could not be made; 2 usage error.
func runDatabaseUsage(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("database usage", flag.ContinueOnError)
	fs.SetOutput(stderr)
	project := fs.String("project", "", "the Neon project id, for example still-queen-56991891 (portfolio-dev)")
	api := fs.String("api", neonusage.DefaultAPI, "Neon's API base address")
	nowFlag := fs.String("now", "", "the time to take as now, RFC 3339 (for tests; default the clock)")
	fs.Usage = func() {
		fmt.Fprintln(stderr, "usage: platformctl database usage --project ID [--api URL] [--now TIME]")
		fmt.Fprintln(stderr, "reads NEON_API_KEY from the environment")
		fs.PrintDefaults()
	}
	rest, status, ok := parseInterleaved(fs, args)
	if !ok {
		return status
	}
	if len(rest) > 0 || *project == "" {
		fs.Usage()
		return exitUsage
	}
	key := os.Getenv("NEON_API_KEY")
	if key == "" {
		fmt.Fprintln(stderr, "platformctl database usage: NEON_API_KEY is not set")
		return exitUsage
	}
	now := time.Now().UTC()
	if *nowFlag != "" {
		t, err := time.Parse(time.RFC3339, *nowFlag)
		if err != nil {
			fmt.Fprintln(stderr, "platformctl database usage: --now is not an RFC 3339 time")
			return exitUsage
		}
		now = t
	}

	ctx, cancel := context.WithTimeout(context.Background(), 60*time.Second)
	defer cancel()
	u, err := neonusage.Client{API: *api, Key: key}.Read(ctx, *project)
	if err != nil {
		if !errors.Is(err, neonusage.ErrRead) {
			err = fmt.Errorf("%w", neonusage.ErrRead)
		}
		fmt.Fprintf(stdout, "%s: %v (R-061)\n", *project, err)
		return exitProblems
	}

	fmt.Fprintf(stdout, "project %s, period %s to %s\n", u.ProjectID,
		u.PeriodStart.Format("2006-01-02"), u.PeriodEnd.Format("2006-01-02"))
	fmt.Fprintf(stdout, "  compute: %.2f of %.0f compute-hours used (%.1f hours active at up to %.2f CU); %.1f at this pace by the period's end\n",
		u.ComputeHours(), neonusage.ComputeHoursLimit, u.ActiveSeconds/3600, u.MaxCU, u.ProjectedComputeHours(now))
	fmt.Fprintf(stdout, "  storage: %.1f of %.0f MB\n", u.StorageBytes/1e6, float64(neonusage.StorageLimitBytes)/1e6)
	problems := u.Problems(now)
	for _, p := range problems {
		fmt.Fprintf(stdout, "%s: %s (R-061)\n", u.ProjectID, p)
	}
	if len(problems) > 0 {
		return exitProblems
	}
	fmt.Fprintln(stdout, "  within every limit and pace")
	return exitOK
}
