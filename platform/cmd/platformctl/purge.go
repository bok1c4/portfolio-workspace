package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"sort"
	"strings"
	"time"
)

func init() { register("purge", runPurge) }

// runPurge implements `platformctl purge`: it asks the count store Worker to
// delete the salts, visitor rows and reservations of earlier days (R-053;
// design, "Monthly record and housekeeping"; T-19). It is the daily job's
// call on the production store; the development store purges itself on
// its first call of each day. The secret comes from COUNT_STORE_SECRET and
// is never printed. The answer must name the environment asked for, so a
// wrong address is caught rather than purged.
//
// Exit status: 0 purged; 1 the store refused, failed or answered for
// another environment; 2 usage error.
func runPurge(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("purge", flag.ContinueOnError)
	fs.SetOutput(stderr)
	store := fs.String("store", "", "the count store Worker's address, for example https://counts-prod.bok1c4.workers.dev")
	env := fs.String("env", "", "the environment the store must answer for: prod or dev")
	fs.Usage = func() {
		fmt.Fprintln(stderr, "usage: platformctl purge --store URL --env prod|dev")
		fmt.Fprintln(stderr, "reads COUNT_STORE_SECRET from the environment")
		fs.PrintDefaults()
	}
	rest, status, ok := parseInterleaved(fs, args)
	if !ok {
		return status
	}
	u, err := url.Parse(*store)
	if len(rest) > 0 || err != nil || u.Host == "" || (u.Scheme != "https" && u.Scheme != "http") ||
		(*env != "prod" && *env != "dev") {
		fs.Usage()
		return exitUsage
	}
	secret := os.Getenv("COUNT_STORE_SECRET")
	if secret == "" {
		fmt.Fprintln(stderr, "platformctl purge: COUNT_STORE_SECRET is not set")
		return exitUsage
	}

	ctx, cancel := context.WithTimeout(context.Background(), 60*time.Second)
	defer cancel()
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, strings.TrimRight(*store, "/")+"/v1/purge", strings.NewReader("{}"))
	if err != nil {
		fmt.Fprintln(stdout, "purge: the request cannot be made (R-053)")
		return exitProblems
	}
	req.Header.Set("Authorization", "Bearer "+secret)
	req.Header.Set("Content-Type", "application/json")
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		fmt.Fprintln(stdout, "purge: the count store did not answer (R-053)")
		return exitProblems
	}
	defer resp.Body.Close()
	raw, _ := io.ReadAll(io.LimitReader(resp.Body, 1<<16))
	var ans struct {
		Env     string         `json:"env"`
		Day     string         `json:"day"`
		Deleted map[string]any `json:"deleted"`
		Error   string         `json:"error"`
	}
	if json.Unmarshal(raw, &ans) != nil {
		fmt.Fprintf(stdout, "purge: HTTP %d, and the answer is not the store's JSON (R-053)\n", resp.StatusCode)
		return exitProblems
	}
	if resp.StatusCode != http.StatusOK {
		// The store's error codes are fixed words (design, "The count store
		// Worker"); nothing else of the answer is printed.
		code := ans.Error
		if strings.ContainsAny(code, " \n") || len(code) > 40 {
			code = "?"
		}
		fmt.Fprintf(stdout, "purge: HTTP %d, %s (R-053)\n", resp.StatusCode, code)
		return exitProblems
	}
	if ans.Env != *env {
		fmt.Fprintf(stdout, "purge: the store answered for %q, not %q: wrong address (R-053)\n", ans.Env, *env)
		return exitProblems
	}
	var tables []string
	for k := range ans.Deleted {
		tables = append(tables, k)
	}
	sort.Strings(tables)
	var parts []string
	for _, k := range tables {
		parts = append(parts, fmt.Sprintf("%s %v", k, ans.Deleted[k]))
	}
	fmt.Fprintf(stdout, "purged the %s store for %s: %s\n", ans.Env, ans.Day, strings.Join(parts, ", "))
	return exitOK
}
