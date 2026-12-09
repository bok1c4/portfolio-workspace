// Package addressscan finds addresses of private networks in the lines a
// change adds (R-082; platform/docs/design-stage-2.md, T-35). The public
// repository must give no address on the home network, so the gate refuses
// a change that adds one.
//
// Scanned: every added line of every changed file. Skipped: test files
// (`_test.go`, `test_*.py`, `*_test.py`, `*_test.sh`, and anything under a
// `tests/` or `testdata/` folder), where made-up private addresses prove
// filters work; and any line marked `private-address-ok`, for the rare
// line that must name a range rather than a machine.
package addressscan

import (
	"bufio"
	"fmt"
	"io"
	"path"
	"regexp"
	"strings"
)

// Marker exempts one line.
const Marker = "private-address-ok"

// private matches IPv4 addresses in 10/8, 172.16/12, 192.168/16 and
// 169.254/16, and IPv6 addresses in fc00::/7 and fe80::/10. (private-address-ok: ranges, no machine)
var private = regexp.MustCompile(`(?i)(?:^|[^0-9.])(` +
	`10\.\d{1,3}\.\d{1,3}\.\d{1,3}` +
	`|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}` +
	`|192\.168\.\d{1,3}\.\d{1,3}` +
	`|169\.254\.\d{1,3}\.\d{1,3}` +
	`)(?:$|[^0-9])` +
	`|(?:^|[^0-9a-f:])(f[cd][0-9a-f]{2}:[0-9a-f:]*:[0-9a-f:]*|fe[89ab][0-9a-f]:[0-9a-f:]*:[0-9a-f:]*)`)

// Finding is one added line that names a private address.
type Finding struct {
	File string
	Line int
}

func (f Finding) String() string {
	return fmt.Sprintf("%s:%d: adds an address of a private network (R-082); mark the line %s only if it names no machine", f.File, f.Line, Marker)
}

// Skipped says whether a file's added lines are not scanned.
func Skipped(file string) bool {
	base := path.Base(file)
	if strings.HasSuffix(base, "_test.go") || strings.HasSuffix(base, "_test.py") || strings.HasSuffix(base, "_test.sh") ||
		(strings.HasPrefix(base, "test_") && strings.HasSuffix(base, ".py")) {
		return true
	}
	for _, part := range strings.Split(path.Dir(file), "/") {
		if part == "tests" || part == "testdata" {
			return true
		}
	}
	return false
}

// Line reports whether one line names a private address and is not marked.
func Line(s string) bool {
	return !strings.Contains(s, Marker) && private.MatchString(s)
}

var hunk = regexp.MustCompile(`^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@`)

// Diff scans the output of `git diff --unified=0 --no-color`. Only the
// file and line number of a finding are given, never the line itself.
func Diff(r io.Reader) ([]Finding, error) {
	var out []Finding
	var file string
	var line int
	sc := bufio.NewScanner(r)
	sc.Buffer(make([]byte, 1<<20), 1<<24)
	for sc.Scan() {
		s := sc.Text()
		switch {
		case strings.HasPrefix(s, "+++ "):
			file = strings.TrimPrefix(strings.TrimPrefix(s, "+++ "), "b/")
			if file == "/dev/null" {
				file = ""
			}
		case strings.HasPrefix(s, "@@"):
			m := hunk.FindStringSubmatch(s)
			if m == nil {
				return nil, fmt.Errorf("cannot read the hunk header %q", s)
			}
			fmt.Sscan(m[1], &line)
		case strings.HasPrefix(s, "+"):
			if file != "" && !Skipped(file) && Line(s[1:]) {
				out = append(out, Finding{file, line})
			}
			line++
		}
	}
	return out, sc.Err()
}
