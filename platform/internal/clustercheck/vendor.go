package clustercheck

import (
	"bufio"
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

// VendorRelPath lists the upstream manifests kept in the repository and
// their SHA-256 (platform/scripts/cluster-vendor.sh writes it).
const VendorRelPath = "platform/cluster/vendor.sha256"

// CheckVendor compares each listed file under platform/cluster/ with its
// recorded SHA-256, so that a vendored manifest is never edited by hand
// (R-065; design "Pinning").
func CheckVendor(root string) []Problem {
	raw, err := os.ReadFile(filepath.Join(root, filepath.FromSlash(VendorRelPath)))
	if err != nil {
		return []Problem{{VendorRelPath, err.Error()}}
	}
	var ps []Problem
	sc := bufio.NewScanner(bytes.NewReader(raw))
	n := 0
	for sc.Scan() {
		line := strings.TrimSpace(sc.Text())
		if line == "" {
			continue
		}
		want, rel, ok := strings.Cut(line, "  ")
		if !ok || len(want) != 64 {
			ps = append(ps, Problem{VendorRelPath, fmt.Sprintf("cannot read the line %q", line)})
			continue
		}
		n++
		where := "platform/cluster/" + rel
		data, err := os.ReadFile(filepath.Join(root, "platform", "cluster", filepath.FromSlash(rel)))
		if err != nil {
			ps = append(ps, Problem{where, err.Error()})
			continue
		}
		sum := sha256.Sum256(data)
		if hex.EncodeToString(sum[:]) != want {
			ps = append(ps, Problem{where, "differs from its recorded SHA-256; vendored manifests change only through scripts/cluster-vendor.sh"})
		}
	}
	if n == 0 {
		ps = append(ps, Problem{VendorRelPath, "lists no file"})
	}
	return ps
}
