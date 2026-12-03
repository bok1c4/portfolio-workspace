package keyrecord

import (
	"fmt"
	"math"
	"regexp"
	"strings"
)

// The secret tripwire (R-040). A key value must never be in the record, so the
// record check fails when a name, identifier or note looks like one.
//
// THIS IS A TRIPWIRE, NOT A GUARANTEE. It catches the common accidents: a
// well-known key prefix, a "Bearer " header, a private key block, and a long
// token of mixed letters and digits with high entropy. A secret that has none
// of these shapes passes. The repository-wide scan of R-040 is the real
// control; this only stops the record itself from being the place a value
// lands. Ordinary identifiers (UUIDs, 32-character hex ids, short words) are
// below the entropy threshold on purpose.

// secretPrefixes start a token that is taken as a provider key, when at least
// minAfterPrefix token characters follow.
var secretPrefixes = []string{
	"sk-", "ghp_", "gho_", "ghs_", "ghu_", "github_pat_", "cfut_", "cfk_", "glc_", "glsa_",
	"xoxb-", "xoxp-", "xoxa-", "xoxs-", "AKIA", "ASIA", "pk_live_", "sk_live_",
}

const (
	minAfterPrefix = 8
	// Tokens at least this long, with letters and digits, are measured.
	minEntropyLen = 24
	// Bits per character. Hex ids and UUIDs stay below 4.1; a random
	// base62 or base64 token is about 5 or more.
	entropyThreshold = 4.3
)

var (
	bearerRe   = regexp.MustCompile(`(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{8,}`)
	tokenRe    = regexp.MustCompile(`[A-Za-z0-9_+/=.-]+`)
	privateKey = "-----BEGIN"
)

// LooksLikeSecret reports whether s looks like a key value by the rules above.
func LooksLikeSecret(s string) bool {
	if strings.Contains(s, privateKey) || bearerRe.MatchString(s) {
		return true
	}
	for _, tok := range tokenRe.FindAllString(s, -1) {
		for _, p := range secretPrefixes {
			if strings.HasPrefix(tok, p) && len(tok)-len(p) >= minAfterPrefix {
				return true
			}
		}
		if len(tok) >= minEntropyLen && hasLetterAndDigit(tok) && entropy(tok) >= entropyThreshold {
			return true
		}
	}
	return false
}

func hasLetterAndDigit(s string) bool {
	var letter, digit bool
	for _, c := range s {
		switch {
		case c >= '0' && c <= '9':
			digit = true
		case c >= 'a' && c <= 'z', c >= 'A' && c <= 'Z':
			letter = true
		}
	}
	return letter && digit
}

// entropy is the Shannon entropy of s in bits per character.
func entropy(s string) float64 {
	counts := map[rune]int{}
	n := 0
	for _, c := range s {
		counts[c]++
		n++
	}
	var h float64
	for _, c := range counts {
		p := float64(c) / float64(n)
		h -= p * math.Log2(p)
	}
	return h
}

// scanSecrets looks at the `name`, `identifier` and `note` of every key in the
// raw document. It names the position, never the text.
func scanSecrets(path string, doc map[string]any) []Problem {
	keys, _ := doc["keys"].([]any)
	var out []Problem
	for i, e := range keys {
		m, ok := e.(map[string]any)
		if !ok {
			continue
		}
		for _, field := range []string{"name", "identifier", "note"} {
			if s, ok := m[field].(string); ok && LooksLikeSecret(s) {
				out = append(out, Problem{Subject: path, Rule: "R-040",
					Message: fmt.Sprintf("keys[%d] `%s` looks like a secret value: a record holds names and identifiers only", i, field)})
			}
		}
	}
	return out
}
