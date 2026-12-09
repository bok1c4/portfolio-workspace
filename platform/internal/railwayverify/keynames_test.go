package railwayverify

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"slices"
	"strings"
	"testing"

	"github.com/bok1c4/portfolio-workspace/platform/internal/keyrecord"
)

const (
	keysProject     = "11111111-1111-4111-8111-111111111111"
	keysEnvironment = "22222222-2222-4222-8222-222222222222"
	keysServiceID   = "33333333-3333-4333-8333-333333333333"
	// A made-up value that looks like a key: it must never come back out.
	fakeValue = "fake-value-must-not-leak-0123456789"
)

// keysServer answers the two queries of KeyNames: the project's services and
// one service's variables. refuse makes the variables query fail with a body
// that holds the made-up value.
func keysServer(t *testing.T, refuse bool) (*httptest.Server, *[]string) {
	t.Helper()
	var seen []string
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		raw, _ := io.ReadAll(r.Body)
		var body struct{ Query string }
		_ = json.Unmarshal(raw, &body)
		seen = append(seen, body.Query)
		switch {
		case strings.Contains(body.Query, "project(id:"):
			_, _ = io.WriteString(w, `{"data":{"project":{"services":{"edges":[{"node":{"id":"`+keysServiceID+`","name":"api"}}]}}}}`)
		case strings.Contains(body.Query, "variables(") && refuse:
			_, _ = io.WriteString(w, `{"errors":[{"message":"`+fakeValue+`"}]}`)
		case strings.Contains(body.Query, "variables("):
			_, _ = io.WriteString(w, `{"data":{"variables":{"COUNT_STORE_SECRET":"`+fakeValue+`","CLOUDFLARE_GATEWAY_TOKEN":"`+fakeValue+`","PLATFORM_ENVIRONMENT":"production"}}}`)
		default:
			http.Error(w, "unexpected query", http.StatusBadRequest)
		}
	}))
	t.Cleanup(s.Close)
	return s, &seen
}

// TestR006RailwayKeyNamesReturnsNamesOnly proves R-006's reader (design
// "Keys on the hosts"): it returns a service's variable names, sorted, and
// nothing of their values; it asks with `unrendered: true` and sends only
// queries; the project's services are read once.
func TestR006RailwayKeyNamesReturnsNamesOnly(t *testing.T) {
	s, seen := keysServer(t, false)
	k := &KeyNames{Client: Client{API: s.URL, Token: "t", Project: keysProject, Environment: keysEnvironment}}
	names, err := k.KeyNames(context.Background(), "api")
	if err != nil {
		t.Fatal(err)
	}
	if !slices.Equal(names, []string{"CLOUDFLARE_GATEWAY_TOKEN", "COUNT_STORE_SECRET", "PLATFORM_ENVIRONMENT"}) {
		t.Fatalf("names = %v", names)
	}
	for _, n := range names {
		if strings.Contains(n, fakeValue) {
			t.Fatal("a value came back")
		}
	}
	if _, err := k.KeyNames(context.Background(), "api"); err != nil {
		t.Fatal(err)
	}
	projectQueries := 0
	for _, q := range *seen {
		if strings.Contains(strings.ToLower(q), "mutation") {
			t.Errorf("a mutation was sent: %q", q)
		}
		if strings.Contains(q, "project(id:") {
			projectQueries++
		}
		if strings.Contains(q, "variables(") && (!strings.Contains(q, "unrendered: true") || !strings.Contains(q, keysServiceID)) {
			t.Errorf("variables query %q: want the service's id and unrendered: true", q)
		}
	}
	if projectQueries != 1 {
		t.Errorf("the project's services were read %d times, want once", projectQueries)
	}
}

// TestR006RailwayKeyNamesUnknownServiceAndRefusal: a service the project does
// not have is keyrecord.ErrServiceNotFound; a refused query is an error that
// quotes nothing of the answer; ids must be Railway ids.
func TestR006RailwayKeyNamesUnknownServiceAndRefusal(t *testing.T) {
	s, _ := keysServer(t, false)
	k := &KeyNames{Client: Client{API: s.URL, Token: "t", Project: keysProject, Environment: keysEnvironment}}
	if _, err := k.KeyNames(context.Background(), "ghost"); !errors.Is(err, keyrecord.ErrServiceNotFound) {
		t.Fatalf("err = %v, want ErrServiceNotFound", err)
	}
	r, _ := keysServer(t, true)
	k = &KeyNames{Client: Client{API: r.URL, Token: "t", Project: keysProject, Environment: keysEnvironment}}
	_, err := k.KeyNames(context.Background(), "api")
	if err == nil || !errors.Is(err, ErrRead) || strings.Contains(err.Error(), fakeValue) {
		t.Fatalf("err = %v: want ErrRead quoting nothing of the answer", err)
	}
	k = &KeyNames{Client: Client{API: s.URL, Token: "t", Project: "not-an-id", Environment: keysEnvironment}}
	if _, err := k.KeyNames(context.Background(), "api"); err == nil || !errors.Is(err, ErrRead) {
		t.Fatalf("err = %v, want ErrRead for a bad id", err)
	}
}
