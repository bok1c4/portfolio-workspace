package railwayverify

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

const serviceID = "f24683ee-16a6-4b2d-9ce2-3e8c0d7fc54c"

// fakeClock moves only when the test sleeps.
type fakeClock struct{ t time.Time }

func (c *fakeClock) now() time.Time { return c.t }
func (c *fakeClock) sleep(_ context.Context, d time.Duration) error {
	c.t = c.t.Add(d)
	return nil
}

// sleepServer answers the two queries of the sleep test; statuses are
// handed out one per deployments query, the last repeated.
func sleepServer(t *testing.T, statuses []string) (*httptest.Server, *int) {
	asked := 0
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		raw, _ := io.ReadAll(r.Body)
		var req struct{ Query string }
		_ = json.Unmarshal(raw, &req)
		switch {
		case strings.HasPrefix(req.Query, "{ project("):
			_, _ = w.Write([]byte(`{"data":{"project":{"services":{"edges":[{"node":{"id":"` + serviceID + `","name":"probe"}}]}}}}`))
		case strings.HasPrefix(req.Query, "{ serviceInstance(") && strings.Contains(req.Query, "activeDeployments"):
			st := statuses[min(asked, len(statuses)-1)]
			asked++
			_, _ = w.Write([]byte(`{"data":{"serviceInstance":{"activeDeployments":[{"status":"` + st + `"}]}}}`))
		case strings.HasPrefix(req.Query, "{ deployments("):
			// What the first weekly run read: the newest deployment was one
			// Railway skipped. The test must not ask this any more.
			t.Errorf("the newest deployment was asked for: %q", req.Query)
			_, _ = w.Write([]byte(`{"data":{"deployments":{"edges":[{"node":{"status":"SKIPPED"}}]}}}`))
		default:
			t.Errorf("unexpected query %q", req.Query)
		}
	}))
	t.Cleanup(s.Close)
	return s, &asked
}

func service(t *testing.T) (*httptest.Server, *int) {
	hits := 0
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		hits++
		_, _ = w.Write([]byte("ok"))
	}))
	t.Cleanup(s.Close)
	return s, &hits
}

func sleepTest(api, url string, clock *fakeClock) SleepTest {
	return SleepTest{
		Client:  Client{API: api, Token: "t", Project: projectID, Environment: envID},
		Service: "probe", URL: url, Limit: 12 * time.Minute, Every: time.Minute,
		Sleep: clock.sleep, Now: clock.now,
	}
}

// TestR026TheServiceSleepsAfterOneRequest proves R-026's second criterion:
// one request, then nothing, and the service is asleep within the limit;
// the second request wakes it and is answered.
func TestR026TheServiceSleepsAfterOneRequest(t *testing.T) {
	api, _ := sleepServer(t, []string{"SUCCESS", "SUCCESS", "SUCCESS", "SUCCESS", "SUCCESS", "SUCCESS", "SUCCESS", "SUCCESS", "SLEEPING"})
	svc, hits := service(t)
	clock := &fakeClock{t: time.Date(2026, 12, 7, 0, 0, 0, 0, time.UTC)}
	r, err := sleepTest(api.URL, svc.URL, clock).Run(context.Background())
	if err != nil {
		t.Fatal(err)
	}
	if !r.Asleep || r.AfterIt != 9*time.Minute || *hits != 2 {
		t.Fatalf("result %+v, %d requests; want asleep after 9 minutes and 2 requests", r, *hits)
	}
}

// TestR026AServiceThatStaysAwakeFails proves the failing side: still awake
// when the limit has passed, and no second request is sent.
func TestR026AServiceThatStaysAwakeFails(t *testing.T) {
	api, asked := sleepServer(t, []string{"SUCCESS"})
	svc, hits := service(t)
	clock := &fakeClock{t: time.Date(2026, 12, 7, 0, 0, 0, 0, time.UTC)}
	r, err := sleepTest(api.URL, svc.URL, clock).Run(context.Background())
	if err != nil {
		t.Fatal(err)
	}
	if r.Asleep || r.Status != "SUCCESS" || *asked != 12 || *hits != 1 {
		t.Fatalf("result %+v, %d readings, %d requests; want awake after 12 readings and 1 request", r, *asked, *hits)
	}
}

// TestR026AServiceThatDoesNotAnswerCannotBeTested: without a first answer
// there is nothing to wait for.
func TestR026AServiceThatDoesNotAnswerCannotBeTested(t *testing.T) {
	api, _ := sleepServer(t, []string{"SLEEPING"})
	down := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusBadGateway)
	}))
	defer down.Close()
	clock := &fakeClock{t: time.Now()}
	_, err := sleepTest(api.URL, down.URL, clock).Run(context.Background())
	if err == nil || !strings.Contains(err.Error(), "HTTP 502") {
		t.Fatalf("got %v", err)
	}
	st := sleepTest(api.URL, down.URL, clock)
	st.Service = "nope"
	if _, err := st.Run(context.Background()); !errors.Is(err, ErrRead) {
		t.Fatalf("an unknown service must fail the reading, got %v", err)
	}
}

// TestR026ASleepingServiceWithASkippedLaterDeploymentIsAsleep proves the
// fix of 2026-12-07: what counts is the deployment that serves, and a
// sleeping one among several active ones is asleep only when all sleep.
func TestR026ASleepingServiceWithASkippedLaterDeploymentIsAsleep(t *testing.T) {
	answers := []string{
		`{"data":{"serviceInstance":{"activeDeployments":[{"status":"SLEEPING"}]}}}`,
		`{"data":{"serviceInstance":{"activeDeployments":[{"status":"SLEEPING"},{"status":"SUCCESS"}]}}}`,
	}
	calls := 0
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		raw, _ := io.ReadAll(r.Body)
		if !strings.Contains(string(raw), "activeDeployments") {
			t.Errorf("unexpected query %s", raw)
		}
		_, _ = w.Write([]byte(answers[min(calls, len(answers)-1)]))
		calls++
	}))
	defer s.Close()
	c := Client{API: s.URL, Token: "t", Project: projectID, Environment: envID}
	if st, err := c.DeploymentStatus(context.Background(), serviceID); err != nil || st != StatusSleeping {
		t.Fatalf("one sleeping deployment: status %q, %v; want SLEEPING", st, err)
	}
	if st, err := c.DeploymentStatus(context.Background(), serviceID); err != nil || st != "SUCCESS" {
		t.Fatalf("one of two awake: status %q, %v; want SUCCESS", st, err)
	}
}
