package telemetry

import (
	"bytes"
	"encoding/json"
	"net"
	"net/http"
	"net/url"
	"regexp"
	"sort"
	"strings"
	"sync"
	"unicode"

	commonpb "go.opentelemetry.io/proto/otlp/common/v1"
	"google.golang.org/protobuf/reflect/protoreflect"
)

const redacted = "[redacted]"

// C002-15: attributes that identify the client's network address.
var addressNames = []string{
	"client.address", "client.port", "network.peer.address", "network.peer.port",
	"http.request.header.forwarded", "http.request.header.x-forwarded-for",
	"http.request.header.x-real-ip", "http.request.header.cf-connecting-ip",
	"http.request.header.true-client-ip", "http.client_ip", "net.peer.ip",
	"net.sock.peer.addr", "net.sock.peer.port", "net.peer.port", "net.peer.name",
}

// C002-14: the query string of a URL can carry a key (?key=...), so it is cut
// from these attributes and "url.query" is dropped altogether.
var (
	urlAttributes  = map[string]bool{"url.full": true, "url.original": true, "http.url": true, "http.target": true}
	queryAttribute = map[string]bool{"url.query": true}
)

// Headers that carry the visitor's address (C002-15). The values of these
// headers, and the peer address, are masked for the length of a request.
var forwardingHeaders = []string{"X-Forwarded-For", "Forwarded", "X-Real-IP", "CF-Connecting-IP", "True-Client-IP"}

// C002-14: whole name segments (split on . _ - and case changes) that mean a credential.
var credentialSegments = map[string]bool{
	"authorization": true, "cookie": true, "cookies": true, "password": true, "passwd": true,
	"secret": true, "secrets": true, "token": true, "credential": true, "credentials": true,
	"apikey": true, "bearer": true, "key": true, "keys": true,
}

// Segments that make "token" a count or a label, not a credential:
// portfolio.llm.token_count, gen_ai.token.type, gen_ai.usage.*.
var notACredentialWithToken = map[string]bool{"count": true, "counts": true, "type": true, "usage": true, "limit": true, "budget": true}

// nameSegments splits an attribute or variable name into lower case segments.
func nameSegments(name string) []string {
	var segs []string
	var cur []rune
	flush := func() {
		if len(cur) > 0 {
			segs = append(segs, strings.ToLower(string(cur)))
			cur = cur[:0]
		}
	}
	var prev rune
	for _, r := range name {
		switch {
		case r == '.' || r == '_' || r == '-' || r == ' ' || r == '/' || r == ':':
			flush()
		case unicode.IsUpper(r) && unicode.IsLower(prev):
			flush()
			cur = append(cur, r)
		default:
			cur = append(cur, r)
		}
		prev = r
	}
	flush()
	return segs
}

func isCredentialName(name string) bool {
	segs := nameSegments(name)
	exempt := strings.HasPrefix(strings.ToLower(name), "gen_ai.")
	for _, s := range segs {
		if notACredentialWithToken[s] {
			exempt = true
		}
	}
	for _, s := range segs {
		if s == "token" {
			if !exempt {
				return true
			}
			continue
		}
		if credentialSegments[s] {
			return true
		}
	}
	return false
}

// isSecretEnvName: the name of an environment variable that holds a key.
func isSecretEnvName(name string) bool {
	for _, s := range nameSegments(name) {
		switch s {
		case "key", "keys", "token", "secret", "secrets", "password", "passwd", "credential", "credentials", "apikey":
			return true
		}
	}
	return false
}

func normaliseName(name string) string {
	name = strings.ToLower(name)
	for _, prefix := range []string{"http.request.header.", "http.response.header."} {
		if strings.HasPrefix(name, prefix) {
			return prefix + strings.ReplaceAll(name[len(prefix):], "_", "-")
		}
	}
	return name
}

var hexTriplet = regexp.MustCompile(`%[0-9A-F]{2}`)

// forms returns a value as it can show up in a URL or a JSON document, besides as is.
func forms(value string) []string {
	set := map[string]bool{value: true}
	add := func(s string) {
		if s != "" {
			set[s] = true
		}
	}
	for _, e := range []string{url.QueryEscape(value), url.PathEscape(value), strings.ReplaceAll(url.QueryEscape(value), "+", "%20")} {
		add(e)
		add(hexTriplet.ReplaceAllStringFunc(e, strings.ToLower))
	}
	for _, escapeHTML := range []bool{true, false} {
		var b bytes.Buffer
		enc := json.NewEncoder(&b)
		enc.SetEscapeHTML(escapeHTML)
		if enc.Encode(value) == nil {
			s := strings.TrimSpace(b.String())
			if len(s) >= 2 {
				add(s[1 : len(s)-1])
			}
		}
	}
	out := make([]string, 0, len(set))
	for s := range set {
		out = append(out, s)
	}
	return out
}

// filter drops credential and address attributes and masks key values. It is
// applied to the encoded protobuf of all three signals just before sending, so
// spans, events, links, log records, metric points and resources are all
// covered, whatever put the value there. It is safe for concurrent use.
type filter struct {
	mu      sync.RWMutex
	secrets map[string]bool // every form of every key value
	held    map[string]int  // addresses of requests in progress, with a count
	dropped map[string]bool // address names, fixed at Setup
	extra   []string        // configured client-address headers, fixed at Setup
}

func newFilter() *filter {
	f := &filter{secrets: map[string]bool{}, held: map[string]int{}, dropped: map[string]bool{}}
	for _, n := range addressNames {
		f.dropped[n] = true
	}
	return f
}

func (f *filter) addAddressHeader(header string) {
	f.dropped[normaliseName("http.request.header."+header)] = true
	f.extra = append(f.extra, header)
}

func (f *filter) addSecret(value string, minimum int) {
	value = strings.TrimSpace(value)
	if len(value) < minimum {
		return
	}
	f.mu.Lock()
	defer f.mu.Unlock()
	for _, form := range forms(value) {
		f.secrets[form] = true
	}
}

// holdAddresses masks the given values everywhere until the returned function runs.
func (f *filter) holdAddresses(values []string) (release func()) {
	if len(values) == 0 {
		return func() {}
	}
	f.mu.Lock()
	for _, v := range values {
		f.held[v]++
	}
	f.mu.Unlock()
	var once sync.Once
	return func() {
		once.Do(func() {
			f.mu.Lock()
			for _, v := range values {
				if f.held[v]--; f.held[v] <= 0 {
					delete(f.held, v)
				}
			}
			f.mu.Unlock()
		})
	}
}

type snapshot struct {
	f       *filter
	secrets []string // longest first, so that a key containing another key is fully masked
}

func (f *filter) snapshot() snapshot {
	f.mu.RLock()
	defer f.mu.RUnlock()
	all := make([]string, 0, len(f.secrets)+len(f.held))
	for s := range f.secrets {
		all = append(all, s)
	}
	for s := range f.held {
		all = append(all, s)
	}
	sort.Slice(all, func(i, j int) bool { return len(all[i]) > len(all[j]) })
	return snapshot{f: f, secrets: all}
}

func (s snapshot) mask(text string) string {
	for _, secret := range s.secrets {
		if strings.Contains(text, secret) {
			text = strings.ReplaceAll(text, secret, redacted)
		}
	}
	return text
}

func (s snapshot) drops(key string) bool {
	n := normaliseName(key)
	return s.f.dropped[n] || queryAttribute[n] || isCredentialName(key)
}

func stripQuery(u string) string {
	if i := strings.IndexAny(u, "?#"); i >= 0 {
		return u[:i]
	}
	return u
}

const keyValueName protoreflect.FullName = "opentelemetry.proto.common.v1.KeyValue"

// scrub removes and masks, in place, throughout a protobuf message.
func (s snapshot) scrub(m protoreflect.Message) {
	type set struct {
		fd protoreflect.FieldDescriptor
		v  protoreflect.Value
	}
	var sets []set
	m.Range(func(fd protoreflect.FieldDescriptor, v protoreflect.Value) bool {
		switch {
		case fd.IsMap():
		case fd.IsList():
			list := v.List()
			switch {
			case fd.Message() != nil:
				if fd.Message().FullName() == keyValueName {
					s.filterKeyValues(list)
				}
				for i := 0; i < list.Len(); i++ {
					s.scrub(list.Get(i).Message())
				}
			case fd.Kind() == protoreflect.StringKind:
				for i := 0; i < list.Len(); i++ {
					list.Set(i, protoreflect.ValueOfString(s.mask(list.Get(i).String())))
				}
			}
		case fd.Message() != nil:
			s.scrub(v.Message())
		case fd.Kind() == protoreflect.StringKind:
			if masked := s.mask(v.String()); masked != v.String() {
				sets = append(sets, set{fd, protoreflect.ValueOfString(masked)})
			}
		case fd.Kind() == protoreflect.BytesKind && fd.Name() == "bytes_value":
			for _, secret := range s.secrets {
				if bytes.Contains(v.Bytes(), []byte(secret)) {
					sets = append(sets, set{fd, protoreflect.ValueOfBytes([]byte(redacted))})
					break
				}
			}
		}
		return true
	})
	for _, x := range sets {
		m.Set(x.fd, x.v)
	}
}

func (s snapshot) filterKeyValues(list protoreflect.List) {
	var keep []protoreflect.Message
	for i := 0; i < list.Len(); i++ {
		msg := list.Get(i).Message()
		kv, ok := msg.Interface().(*commonpb.KeyValue)
		if !ok || s.drops(kv.GetKey()) {
			continue
		}
		if urlAttributes[strings.ToLower(kv.GetKey())] {
			if sv, ok := kv.GetValue().GetValue().(*commonpb.AnyValue_StringValue); ok {
				sv.StringValue = stripQuery(sv.StringValue)
			}
		}
		keep = append(keep, msg)
	}
	if len(keep) == list.Len() {
		return
	}
	list.Truncate(0)
	for _, msg := range keep {
		list.Append(protoreflect.ValueOfMessage(msg))
	}
}

// addressValues collects the visitor's address as an incoming request carries
// it: the forwarding headers (and the configured ones) and the peer address.
// These values are masked everywhere for the length of the request (C002-15).
func addressValues(h http.Header, extraHeaders []string, remote string) []string {
	seen := map[string]bool{}
	var out []string
	add := func(v string) {
		v = strings.Trim(strings.TrimSpace(v), `"'[]`)
		if len(v) >= 3 && !seen[v] {
			seen[v] = true
			out = append(out, v)
		}
	}
	addAddress := func(v string) {
		add(v)
		if host, _, err := net.SplitHostPort(strings.Trim(strings.TrimSpace(v), `"'`)); err == nil {
			add(host)
		}
	}
	names := append(append([]string(nil), forwardingHeaders...), extraHeaders...)
	for key, values := range h {
		for _, name := range names {
			if !strings.EqualFold(key, name) {
				continue
			}
			for _, value := range values {
				add(value)
				for _, token := range strings.FieldsFunc(value, func(r rune) bool { return r == ',' || r == ';' }) {
					token = strings.TrimSpace(token)
					if len(token) > 4 && strings.EqualFold(token[:4], "for=") {
						token = token[4:]
					}
					addAddress(token)
				}
			}
		}
	}
	if remote != "" {
		addAddress(remote)
	}
	return out
}
