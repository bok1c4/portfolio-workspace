package neonusage

import (
	"context"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

var (
	start = time.Date(2026, 12, 1, 0, 0, 0, 0, time.UTC)
	end   = time.Date(2027, 1, 1, 0, 0, 0, 0, time.UTC)
	mid   = time.Date(2026, 12, 16, 12, 0, 0, 0, time.UTC) // half of the period
)

func usage(activeHours, storageMB, maxCU float64) Usage {
	return Usage{ProjectID: "p", PeriodStart: start, PeriodEnd: end,
		ActiveSeconds: activeHours * 3600, StorageBytes: storageMB * 1e6, MaxCU: maxCU}
}

func has(ps []string, part string) bool {
	for _, p := range ps {
		if strings.Contains(p, part) {
			return true
		}
	}
	return false
}

// TestR061WithinPaceAndLimitsIsQuiet proves R-061: a month used at a pace
// that ends inside the plan, and storage under half, raise nothing.
func TestR061WithinPaceAndLimitsIsQuiet(t *testing.T) {
	// 100 active hours at 0.25 CU by mid-month: 25 compute-hours, 50 by the end.
	if ps := usage(100, 30, 0.25).Problems(mid); len(ps) > 0 {
		t.Fatalf("want no problem, got %v", ps)
	}
}

// TestR061PaceOverTheLimitWarns proves R-061's warning "when the month's
// pace would pass the limit", before the limit is near.
func TestR061PaceOverTheLimitWarns(t *testing.T) {
	// 220 active hours by mid-month: 55 compute-hours, 110 at the end.
	u := usage(220, 30, 0.25)
	if got := u.ProjectedComputeHours(mid); got < 109 || got > 111 {
		t.Fatalf("projected %.1f, want about 110", got)
	}
	ps := u.Problems(mid)
	if !has(ps, "at this pace") {
		t.Fatalf("want a pace warning, got %v", ps)
	}
	if !has(ps, "more than half") {
		t.Fatalf("55 of 100 is more than half; got %v", ps)
	}
}

// TestR061MoreThanHalfOfStorageWarns proves R-061's "more than half of
// either limit" for storage.
func TestR061MoreThanHalfOfStorageWarns(t *testing.T) {
	if ps := usage(1, 501, 0.25).Problems(mid); !has(ps, "storage") {
		t.Fatalf("want a storage warning, got %v", ps)
	}
	if ps := usage(1, 499, 0.25).Problems(mid); len(ps) > 0 {
		t.Fatalf("499 MB is under half; got %v", ps)
	}
}

// TestR061ComputeAboveTheFixedSizeWarns proves C011-15: a compute that may
// grow past 0.25 CU spends the month faster, and that alone is reported.
func TestR061ComputeAboveTheFixedSizeWarns(t *testing.T) {
	if ps := usage(1, 1, 2).Problems(mid); !has(ps, "above the fixed 0.25 CU") {
		t.Fatalf("want a size warning, got %v", ps)
	}
	// Counted at the largest size, so the same hours weigh eight times more.
	if got := usage(4, 1, 2).ComputeHours(); got != 8 {
		t.Fatalf("4 hours at up to 2 CU = %v compute-hours, want 8", got)
	}
}

// TestR061FirstHoursAreNotCarriedToAnAbsurdMonth: the pace is taken over
// at least a day, so one busy first hour does not warn by itself.
func TestR061FirstHoursAreNotCarriedToAnAbsurdMonth(t *testing.T) {
	firstHour := start.Add(time.Hour)
	// One active hour in the first hour: 0.25 compute-hours. Over one day
	// carried to 31 days that is 7.75, not 186.
	if got := usage(1, 1, 0.25).ProjectedComputeHours(firstHour); got > 8 {
		t.Fatalf("projected %.2f, want at most 7.75", got)
	}
}

const projectBody = `{"project":{"id":"p","active_time_seconds":360000,"synthetic_storage_size":30000000,
"consumption_period_start":"2026-12-01T00:00:00Z","consumption_period_end":"2027-01-01T00:00:00Z"}}`

const endpointsBody = `{"endpoints":[{"id":"ep-1","autoscaling_limit_min_cu":0.25,"autoscaling_limit_max_cu":0.25}]}`

func server(t *testing.T, project, endpoints string, status int) (*httptest.Server, *[]string) {
	t.Helper()
	var auth []string
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		auth = append(auth, r.Header.Get("Authorization"))
		if r.Method != http.MethodGet {
			t.Errorf("method %s: the reading only reads", r.Method)
		}
		w.WriteHeader(status)
		switch r.URL.Path {
		case "/projects/p":
			_, _ = w.Write([]byte(project))
		case "/projects/p/endpoints":
			_, _ = w.Write([]byte(endpoints))
		default:
			t.Errorf("unexpected path %s", r.URL.Path)
		}
	}))
	t.Cleanup(s.Close)
	return s, &auth
}

// TestR061ReadsTheRecordedAnswers proves the reading on recorded answers of
// Neon's API: the fields it takes, and the key sent only as a bearer token.
func TestR061ReadsTheRecordedAnswers(t *testing.T) {
	s, auth := server(t, projectBody, endpointsBody, http.StatusOK)
	u, err := Client{API: s.URL, Key: "test-key"}.Read(context.Background(), "p")
	if err != nil {
		t.Fatal(err)
	}
	if u.ActiveSeconds != 360000 || u.StorageBytes != 30e6 || u.MaxCU != 0.25 ||
		!u.PeriodStart.Equal(start) || !u.PeriodEnd.Equal(end) {
		t.Fatalf("read %+v", u)
	}
	if u.ComputeHours() != 25 {
		t.Fatalf("100 active hours at 0.25 CU = %v compute-hours, want 25", u.ComputeHours())
	}
	for _, a := range *auth {
		if a != "Bearer test-key" {
			t.Fatalf("Authorization %q", a)
		}
	}
}

// TestR061AMissingFieldIsAProblemNotAZero: an answer without a field the
// reading needs fails it, naming the field.
func TestR061AMissingFieldIsAProblemNotAZero(t *testing.T) {
	body := strings.Replace(projectBody, `"active_time_seconds":360000,`, "", 1)
	s, _ := server(t, body, endpointsBody, http.StatusOK)
	_, err := Client{API: s.URL, Key: "k"}.Read(context.Background(), "p")
	if !errors.Is(err, ErrRead) || !strings.Contains(err.Error(), "active_time_seconds") {
		t.Fatalf("want a read error naming the field, got %v", err)
	}
	s, _ = server(t, projectBody, `{"endpoints":[]}`, http.StatusOK)
	if _, err := (Client{API: s.URL, Key: "k"}).Read(context.Background(), "p"); !errors.Is(err, ErrRead) {
		t.Fatalf("no endpoints must fail, got %v", err)
	}
}

// TestR061ARefusedKeySaysOnlyTheStatus: a refused or failed request names
// the request and the status, never the answer's body, which could hold
// anything.
func TestR061ARefusedKeySaysOnlyTheStatus(t *testing.T) {
	s, _ := server(t, `{"message":"secret-looking text"}`, "", http.StatusUnauthorized)
	_, err := Client{API: s.URL, Key: "k"}.Read(context.Background(), "p")
	if !errors.Is(err, ErrRead) || !strings.Contains(err.Error(), "HTTP 401") ||
		strings.Contains(err.Error(), "secret-looking") {
		t.Fatalf("got %v", err)
	}
}

// TestR061AProjectIDCannotLeaveItsPath: a project id with a path character
// is refused before any request.
func TestR061AProjectIDCannotLeaveItsPath(t *testing.T) {
	for _, id := range []string{"", "p/../x", "p?x", "p#x"} {
		if _, err := (Client{API: "http://127.0.0.1:1", Key: "k"}).Read(context.Background(), id); !errors.Is(err, ErrRead) {
			t.Errorf("id %q: got %v", id, err)
		}
	}
}
