package telemetry

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/netip"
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

// --- names (C002-14) ------------------------------------------------------------

// A name is a credential when its LAST segment (split on . _ - and case changes) is one of these.
var credentialLastSegments = map[string]bool{
	"authorization": true, "cookie": true, "password": true, "passwd": true, "secret": true,
	"credential": true, "credentials": true, "apikey": true, "token": true,
}

// "key" is a credential only after one of these segments (api_key, access-key, x-api-key ...).
var keyPrefixSegments = map[string]bool{"api": true, "access": true, "secret": true, "private": true, "signing": true, "auth": true}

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

// tokenIsALabel: the names in which the segment "token" is a count or a type, not a credential,
// decided by position: <...>token(s)_count, token_type, gen_ai.usage.*, portfolio.llm.*.
func tokenIsALabel(lower string, segs []string) bool {
	if strings.HasPrefix(lower, "gen_ai.usage.") || strings.HasPrefix(lower, "portfolio.llm.") {
		return true
	}
	n := len(segs)
	if n >= 2 && segs[n-1] == "count" && (segs[n-2] == "token" || segs[n-2] == "tokens") {
		return true
	}
	return n >= 2 && segs[n-1] == "type" && segs[n-2] == "token"
}

func isCredentialName(name string) bool {
	segs := nameSegments(name)
	n := len(segs)
	if n == 0 {
		return false
	}
	if credentialLastSegments[segs[n-1]] {
		return true
	}
	if segs[n-1] == "key" && n >= 2 && keyPrefixSegments[segs[n-2]] {
		return true
	}
	for _, s := range segs[:n-1] {
		if s == "token" { // refresh_token_usage: the token is the credential
			return !tokenIsALabel(strings.ToLower(name), segs)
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

// --- values ----------------------------------------------------------------------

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

// shortSecret: a key shorter than this is masked only where it is not part of a longer word.
const shortSecret = 12

func isAlnum(b byte) bool {
	return b >= '0' && b <= '9' || b >= 'a' && b <= 'z' || b >= 'A' && b <= 'Z'
}

// continuesSecret: a character that makes a match part of a longer word.
func continuesSecret(b byte) bool { return isAlnum(b) || b == '_' || b == '-' }

// continuesText: the same for a non-IP visitor value.
func continuesText(b byte) bool { return isAlnum(b) || b == '.' || b == ':' }

// replaceBounded replaces occurrences of needle that are not touched by a character that continues them.
func replaceBounded(text, needle string, continues func(byte) bool) string {
	if needle == "" || !strings.Contains(text, needle) {
		return text
	}
	var out strings.Builder
	last, from := 0, 0
	for {
		i := strings.Index(text[from:], needle)
		if i < 0 {
			break
		}
		i += from
		end := i + len(needle)
		if (i > 0 && continues(text[i-1])) || (end < len(text) && continues(text[end])) {
			from = i + 1
			continue
		}
		out.WriteString(text[last:i])
		out.WriteString(redacted)
		last, from = end, end
	}
	out.WriteString(text[last:])
	return out.String()
}

// --- addresses (C002-15) -----------------------------------------------------------

// heldValue is one visitor value to mask: a parsed address, or else a text.
type heldValue struct {
	addr netip.Addr
	text string
}

// normAddr: the zone and the IPv4-mapped form are dropped, so every form of an address is one value.
func normAddr(a netip.Addr) netip.Addr { return a.Unmap().WithZone("") }

// parseAddrLoose reads an address as it appears in headers and logs: with or
// without brackets, port, zone, in any case, IPv4-mapped or not.
func parseAddrLoose(s string) (netip.Addr, bool) {
	s = strings.TrimSpace(strings.Trim(strings.TrimSpace(s), `"'`))
	if s == "" || len(s) > 64 {
		return netip.Addr{}, false
	}
	if a, err := netip.ParseAddr(s); err == nil {
		return normAddr(a), true
	}
	if ap, err := netip.ParseAddrPort(s); err == nil {
		return normAddr(ap.Addr()), true
	}
	if strings.HasPrefix(s, "[") && strings.HasSuffix(s, "]") {
		if a, err := netip.ParseAddr(s[1 : len(s)-1]); err == nil {
			return normAddr(a), true
		}
	}
	return netip.Addr{}, false
}

func isRunChar(b byte) bool {
	return isAlnum(b) || b == ':' || b == '.' || b == '%' || b == '[' || b == ']'
}

func isHexOrSep(b byte) bool {
	return b >= '0' && b <= '9' || b >= 'a' && b <= 'f' || b >= 'A' && b <= 'F' || b == ':' || b == '.' || b == '%' || b == '[' || b == ']'
}

// matchSpan finds, within a run of address-like characters, the part that is a
// held address, and says where it is.
func matchSpan(run string, held map[netip.Addr]bool) (int, int, bool) {
	is := func(s string) bool {
		a, ok := parseAddrLoose(s)
		return ok && held[a]
	}
	if is(run) {
		return 0, len(run), true
	}
	if t := strings.TrimRight(run, ".:"); t != run && t != "" && is(t) { // end of a sentence
		return 0, len(t), true
	}
	// "ip:10.0.0.1": a label, then a separator, then the address.
	k := -1
	for i := len(run) - 1; i >= 0; i-- {
		if !isHexOrSep(run[i]) {
			k = i
			break
		}
	}
	if k >= 0 && k+1 < len(run) && (run[k+1] == ':' || run[k+1] == '.') {
		rest := run[k+1:]
		lead := len(rest) - len(strings.TrimLeft(rest, ".:"))
		core := strings.TrimRight(rest[lead:], ".:")
		if core != "" && is(core) {
			return k + 1 + lead, k + 1 + lead + len(core), true
		}
	}
	return 0, 0, false
}

// maskAddresses replaces every form of a held address in text. A run of
// address-like characters is an address only as a whole, so 10.0.0.12 is not 10.0.0.1.
func maskAddresses(text string, held map[netip.Addr]bool) string {
	if len(held) == 0 {
		return text
	}
	var out strings.Builder
	last := 0
	for i := 0; i < len(text); {
		if !isRunChar(text[i]) {
			i++
			continue
		}
		j := i
		for j < len(text) && isRunChar(text[j]) {
			j++
		}
		if s, e, ok := matchSpan(text[i:j], held); ok {
			out.WriteString(text[last : i+s])
			out.WriteString(redacted)
			last = i + e
		}
		i = j
	}
	out.WriteString(text[last:])
	return out.String()
}

// --- the filter ----------------------------------------------------------------------

// filter drops credential and address attributes and masks key values. It is
// applied to the encoded protobuf of all three signals just before sending, so
// spans, events, links, log records, metric points and resources are all
// covered, whatever put the value there. It is safe for concurrent use.
type filter struct {
	mu       sync.RWMutex
	secrets  map[string]bool    // every form of every key value
	heldAddr map[netip.Addr]int // visitor addresses of requests in progress, with a count
	heldText map[string]int     // visitor values that are not addresses
	dropped  map[string]bool    // address names, fixed at Setup
	extra    []string           // configured client-address headers, fixed at Setup
}

func newFilter() *filter {
	f := &filter{secrets: map[string]bool{}, heldAddr: map[netip.Addr]int{}, heldText: map[string]int{}, dropped: map[string]bool{}}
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
func (f *filter) holdAddresses(values []heldValue) (release func()) {
	if len(values) == 0 {
		return func() {}
	}
	f.mu.Lock()
	for _, v := range values {
		if v.addr.IsValid() {
			f.heldAddr[v.addr]++
		} else {
			f.heldText[v.text]++
		}
	}
	f.mu.Unlock()
	var once sync.Once
	return func() {
		once.Do(func() {
			f.mu.Lock()
			defer f.mu.Unlock()
			for _, v := range values {
				if v.addr.IsValid() {
					if f.heldAddr[v.addr]--; f.heldAddr[v.addr] <= 0 {
						delete(f.heldAddr, v.addr)
					}
				} else if f.heldText[v.text]--; f.heldText[v.text] <= 0 {
					delete(f.heldText, v.text)
				}
			}
		})
	}
}

// snapshot is the filter as it stands at one moment. A flush takes it BEFORE it
// takes the held data, so a request that ends meanwhile cannot take its address
// out from under records of it that the flush holds (C002-15).
type snapshot struct {
	f     *filter
	long  []string // plain replacement, longest first so that a key containing another key is fully masked
	short []string // keys shorter than shortSecret: only where not part of a longer word
	text  []string
	addrs map[netip.Addr]bool
}

func (f *filter) snapshot() snapshot {
	f.mu.RLock()
	defer f.mu.RUnlock()
	s := snapshot{f: f, addrs: make(map[netip.Addr]bool, len(f.heldAddr))}
	for v := range f.secrets {
		if len(v) < shortSecret {
			s.short = append(s.short, v)
		} else {
			s.long = append(s.long, v)
		}
	}
	for v := range f.heldText {
		s.text = append(s.text, v)
	}
	for a := range f.heldAddr {
		s.addrs[a] = true
	}
	for _, l := range [][]string{s.long, s.short, s.text} {
		l := l
		sort.Slice(l, func(i, j int) bool { return len(l[i]) > len(l[j]) })
	}
	return s
}

func (s snapshot) mask(text string) string {
	for _, secret := range s.long {
		if strings.Contains(text, secret) {
			text = strings.ReplaceAll(text, secret, redacted)
		}
	}
	for _, secret := range s.short {
		text = replaceBounded(text, secret, continuesSecret)
	}
	for _, v := range s.text {
		text = replaceBounded(text, v, continuesText)
	}
	return maskAddresses(text, s.addrs)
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
			for _, secret := range append(append([]string(nil), s.long...), s.short...) {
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
// Addresses are parsed, so every form of one is masked; a configured header's
// value that is not an address is masked as text (C002-15).
func addressValues(h http.Header, extraHeaders []string, remote string) []heldValue {
	var out []heldValue
	seen := map[string]bool{}
	add := func(a netip.Addr) {
		if k := a.String(); !seen[k] {
			seen[k] = true
			out = append(out, heldValue{addr: a})
		}
	}
	addText := func(v string) {
		v = strings.TrimSpace(v)
		if len(v) >= 3 && !seen["t:"+v] {
			seen["t:"+v] = true
			out = append(out, heldValue{text: v})
		}
	}
	for key, values := range h {
		forwarding, configured := false, false
		for _, name := range forwardingHeaders {
			forwarding = forwarding || strings.EqualFold(key, name)
		}
		for _, name := range extraHeaders {
			configured = configured || strings.EqualFold(key, name)
		}
		if !forwarding && !configured {
			continue
		}
		for _, value := range values {
			found := false
			for _, token := range strings.FieldsFunc(value, func(r rune) bool { return r == ',' || r == ';' }) {
				token = strings.TrimSpace(token)
				if len(token) > 4 && strings.EqualFold(token[:4], "for=") {
					token = token[4:]
				}
				if a, ok := parseAddrLoose(token); ok {
					add(a)
					found = true
				}
			}
			if a, ok := parseAddrLoose(value); ok {
				add(a)
				found = true
			}
			if !found && configured {
				addText(value)
			}
		}
	}
	if a, ok := parseAddrLoose(remote); ok {
		add(a)
	}
	return out
}
