package main

import (
	"bytes"
	"flag"
	"fmt"
	"io"
	osexec "os/exec"
	"strings"

	"github.com/bok1c4/portfolio-workspace/platform/internal/addressscan"
)

func init() { register("addresses scan", runAddressesScan) }

// runAddressesScan refuses a change that adds an address of a private
// network (R-082): `git diff --unified=0 BASE...HEAD`, added lines only.
// With an all-zero base (the first push of a branch) it scans HEAD's own
// commit against its parent.
func runAddressesScan(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("addresses scan", flag.ContinueOnError)
	fs.SetOutput(stderr)
	base := fs.String("base", "", "the commit the change starts from")
	head := fs.String("head", "HEAD", "the commit the change ends at")
	root := fs.String("root", "", "repository root (default: found upwards from the working directory)")
	if _, status, ok := parseInterleaved(fs, args); !ok {
		return status
	}
	if *base == "" {
		fmt.Fprintln(stderr, "usage: platformctl addresses scan --base BASE [--head HEAD]")
		return exitUsage
	}
	r, err := clusterRoot(*root)
	if err != nil {
		fmt.Fprintf(stderr, "addresses scan: %v\n", err)
		return exitProblems
	}
	rng := *base + "..." + *head
	if strings.Trim(*base, "0") == "" {
		rng = *head + "^!"
	}
	var out, errb bytes.Buffer
	cmd := osexec.Command("git", "-C", r, "diff", "--unified=0", "--no-color", "--no-ext-diff", rng)
	cmd.Stdout, cmd.Stderr = &out, &errb
	if err := cmd.Run(); err != nil {
		fmt.Fprintf(stderr, "addresses scan: git diff %s: %v\n%s", rng, err, errb.String())
		return exitProblems
	}
	found, err := addressscan.Diff(&out)
	if err != nil {
		fmt.Fprintf(stderr, "addresses scan: %v\n", err)
		return exitProblems
	}
	for _, f := range found {
		fmt.Fprintf(stderr, "addresses scan: %s\n", f)
	}
	if len(found) > 0 {
		return exitProblems
	}
	fmt.Fprintf(stdout, "addresses scan: no private address added in %s\n", rng)
	return exitOK
}
