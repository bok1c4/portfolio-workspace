package clustercheck

import (
	"fmt"
	"strconv"
	"strings"
)

// suffixes of a Kubernetes memory quantity, in bytes.
var suffixes = []struct {
	s string
	n int64
}{
	{"Ki", 1 << 10}, {"Mi", 1 << 20}, {"Gi", 1 << 30}, {"Ti", 1 << 40},
	{"k", 1e3}, {"M", 1e6}, {"G", 1e9}, {"T", 1e12},
}

// ParseBytes reads a memory quantity such as "512Mi", "1Gi", "128M" or
// "1048576". Fractions and exponents are refused: limits in this folder are
// written plainly.
func ParseBytes(q string) (int64, error) {
	q = strings.TrimSpace(q)
	mult := int64(1)
	num := q
	for _, s := range suffixes {
		if strings.HasSuffix(q, s.s) {
			mult, num = s.n, strings.TrimSuffix(q, s.s)
			break
		}
	}
	n, err := strconv.ParseInt(num, 10, 64)
	if err != nil || n < 0 {
		return 0, fmt.Errorf("memory quantity %q is not a whole number with an optional Ki, Mi, Gi, Ti, k, M, G or T", q)
	}
	return n * mult, nil
}

// FormatBytes writes n in MiB, the unit the check reports in.
func FormatBytes(n int64) string {
	return fmt.Sprintf("%d MiB", n/(1<<20))
}
