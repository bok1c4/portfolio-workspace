package main

import (
	"bytes"
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"time"

	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
	"github.com/bok1c4/portfolio-workspace/platform/internal/keyrecord"
	"github.com/bok1c4/portfolio-workspace/platform/internal/monthlyrecord"
	"github.com/bok1c4/portfolio-workspace/platform/internal/railwayplan"
)

func init() { register("record", runRecord) }

// runRecord implements `platformctl record`: the monthly cost record of
// R-030, checked against R-032 to R-034 and R-049 (T-19). Providers in use
// are those of the key record, and GitHub for CI. Each provider's figure is
// the one the owner typed into costs/manual.yaml (D-058); one that is
// missing is "not measured", never zero. With --store it also reads the
// month's collected figures (each service's highest memory, once `collect`
// writes them) from the count store, and with --write it writes the record
// there, once: the store refuses a month that already has one.
//
// Exit status: 0 the record breaks nothing; 1 a limit is broken, a
// provider is not measured, or a step failed; 2 usage error.
func runRecord(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("record", flag.ContinueOnError)
	fs.SetOutput(stderr)
	var common commonFlags
	common.register(fs)
	month := fs.String("month", "", "the month, YYYY-MM (default: the month before this one, UTC)")
	manualPath := fs.String("manual", "", "the owner's figures (default: platform/costs/manual.yaml under the root)")
	store := fs.String("store", "", "the production count store's address; without it nothing is read from or written to the store")
	env := fs.String("env", "prod", "the environment the store must answer for")
	write := fs.Bool("write", false, "write the record to the store (needs --store)")
	fs.Usage = func() {
		fmt.Fprintln(stderr, "usage: platformctl record [--month YYYY-MM] [--manual FILE] [--store URL [--env prod] [--write]] [--root DIR]")
		fmt.Fprintln(stderr, "with --store, reads COUNT_STORE_SECRET from the environment")
		fs.PrintDefaults()
	}
	rest, status, ok := parseInterleaved(fs, args)
	if !ok {
		return status
	}
	if *month == "" {
		*month = monthlyrecord.PreviousMonth(time.Now())
	}
	if len(rest) > 0 || !monthlyrecord.ValidMonth(*month) || (*write && *store == "") {
		fs.Usage()
		return exitUsage
	}
	secret := os.Getenv("COUNT_STORE_SECRET")
	if *store != "" {
		u, err := url.Parse(*store)
		if err != nil || u.Host == "" || (u.Scheme != "https" && u.Scheme != "http") {
			fs.Usage()
			return exitUsage
		}
		if secret == "" {
			fmt.Fprintln(stderr, "platformctl record: COUNT_STORE_SECRET is not set")
			return exitUsage
		}
	}
	root, schema, err := common.resolve()
	if err != nil {
		fmt.Fprintln(stderr, "platformctl record:", err)
		return exitUsage
	}

	// Providers in use: every provider with an active key, and GitHub.
	inUse, problem := providersInUse(root)
	if problem != "" {
		fmt.Fprintln(stdout, problem)
		return exitProblems
	}
	// Services and their budgets, from the descriptions.
	res, err := description.Check(schema, description.Options{Root: root})
	if err != nil || len(res.Problems) > 0 {
		fmt.Fprintln(stdout, "record: the descriptions fail validation, so the budgets cannot be read (R-049)")
		return exitProblems
	}
	if *manualPath == "" {
		*manualPath = filepath.Join(root, "platform", "costs", "manual.yaml")
	}
	raw, err := os.ReadFile(*manualPath)
	if err != nil {
		fmt.Fprintln(stdout, "record: cannot read costs/manual.yaml (R-030)")
		return exitProblems
	}
	manual, problems := monthlyrecord.ParseManual(raw)
	if len(problems) > 0 {
		for _, p := range problems {
			fmt.Fprintln(stdout, p)
		}
		return exitProblems
	}

	peaks := map[string]*float64{}
	if *store != "" {
		if msg := readPeaks(*store, *env, secret, *month, peaks); msg != "" {
			fmt.Fprintln(stdout, msg)
			return exitProblems
		}
	}
	var services []monthlyrecord.Service
	for _, p := range railwayplan.Build(res.Descriptions) {
		services = append(services, monthlyrecord.Service{Name: p.Service, BudgetMB: p.MemoryBudgetMB, PeakMB: peaks[p.Service]})
	}
	rec := monthlyrecord.Build(*month, inUse, manual, services)

	fmt.Fprintf(stdout, "record for %s\n", rec.Month)
	for _, r := range rec.Rows {
		usd := "not measured"
		if r.USD != nil {
			usd = fmt.Sprintf("%.2f USD", *r.USD)
		}
		fmt.Fprintf(stdout, "  %-12s %-14s %s\n", r.Provider, usd, r.Source)
	}
	fmt.Fprintf(stdout, "  total        %.2f USD\n", rec.TotalUSD)
	for _, s := range rec.Services {
		peak := "not measured"
		if s.PeakMB != nil {
			peak = fmt.Sprintf("%.0f MB", *s.PeakMB)
		}
		fmt.Fprintf(stdout, "  service %-8s budget %d MB, highest %s\n", s.Service, s.BudgetMB, peak)
	}
	for _, n := range rec.Notes {
		fmt.Fprintln(stdout, "note: "+n)
	}
	for _, p := range rec.Problems {
		fmt.Fprintln(stdout, p)
	}

	if *write {
		if msg := writeRecord(*store, secret, rec); msg != "" {
			fmt.Fprintln(stdout, msg)
			return exitProblems
		}
		fmt.Fprintf(stdout, "written to the %s store\n", *env)
	}
	if len(rec.Problems) > 0 {
		return exitProblems
	}
	return exitOK
}

func providersInUse(root string) ([]string, string) {
	schema, err := keyrecord.LoadSchema(filepath.Join(root, recordSchemaRelPath))
	if err != nil {
		return nil, "record: cannot read the key record's schema (R-030)"
	}
	raw, err := os.ReadFile(filepath.Join(root, recordRelPath))
	if err != nil {
		return nil, "record: cannot read the key record (R-030)"
	}
	kr, ps := schema.Parse(recordRelPath, raw)
	if kr == nil || len(ps) > 0 {
		return nil, "record: the key record does not pass its check (R-030)"
	}
	set := map[string]bool{"github": true}
	for _, k := range kr.Keys {
		if k.Active() {
			set[k.Provider] = true
		}
	}
	var out []string
	for p := range set {
		out = append(out, p)
	}
	sort.Strings(out)
	return out, ""
}

// storeCall sends one call to the count store and decodes its JSON answer.
// It returns a message to print on failure, which never quotes the answer
// beyond the store's fixed error word.
func storeCall(method, address, secret string, body any, into any) string {
	var reader io.Reader
	if body != nil {
		raw, _ := json.Marshal(body)
		reader = bytes.NewReader(raw)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 60*time.Second)
	defer cancel()
	req, err := http.NewRequestWithContext(ctx, method, address, reader)
	if err != nil {
		return "the request cannot be made"
	}
	req.Header.Set("Authorization", "Bearer "+secret)
	if body != nil {
		req.Header.Set("Content-Type", "application/json")
	}
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		return "the count store did not answer"
	}
	defer resp.Body.Close()
	raw, _ := io.ReadAll(io.LimitReader(resp.Body, 1<<20))
	var errAns struct {
		Error string `json:"error"`
	}
	if resp.StatusCode != http.StatusOK {
		_ = json.Unmarshal(raw, &errAns)
		code := errAns.Error
		if strings.ContainsAny(code, " \n") || len(code) > 40 {
			code = "?"
		}
		return fmt.Sprintf("HTTP %d, %s", resp.StatusCode, code)
	}
	if json.Unmarshal(raw, into) != nil {
		return "the answer is not the store's JSON"
	}
	return ""
}

func readPeaks(store, env, secret, month string, peaks map[string]*float64) string {
	var ans struct {
		Env     string `json:"env"`
		Figures []struct {
			Key   string `json:"key"`
			Value any    `json:"value"`
		} `json:"figures"`
	}
	if msg := storeCall(http.MethodGet, strings.TrimRight(store, "/")+"/v1/month?month="+url.QueryEscape(month), secret, nil, &ans); msg != "" {
		return "record: reading the month from the count store: " + msg + " (R-030)"
	}
	if ans.Env != env {
		return fmt.Sprintf("record: the store answered for %q, not %q: wrong address (R-030)", ans.Env, env)
	}
	for _, f := range ans.Figures {
		if svc, ok := strings.CutPrefix(f.Key, "memory_peak_mb."); ok {
			if v, isNum := f.Value.(float64); isNum {
				v := v
				peaks[svc] = &v
			}
		}
	}
	return ""
}

func writeRecord(store, secret string, rec monthlyrecord.Record) string {
	body := map[string]any{"month": rec.Month, "monthly": rec.Rows, "service_memory": rec.Services}
	var ans struct {
		Written int `json:"written"`
	}
	if msg := storeCall(http.MethodPost, strings.TrimRight(store, "/")+"/v1/record", secret, body, &ans); msg != "" {
		return "record: writing to the count store: " + msg + " (R-030)"
	}
	return ""
}
