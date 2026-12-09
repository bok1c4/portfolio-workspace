package clustercheck

import (
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"strings"
)

// TagPrefix starts every tag the workspace gives its own images.
const TagPrefix = "tree-"

// Tag is the tag an image's sources give it (design decision (b)): the
// first 16 hexadecimal digits of the SHA-256 of one line per source, in the
// order cluster.yaml lists them, "<path> <git object id>\n". treeOf returns
// the git object id of a path at the commit being checked (a tree for a
// folder, a blob for a file). A change to any source changes the tag; a
// change elsewhere does not.
func Tag(img Image, treeOf func(path string) (string, error)) (string, error) {
	h := sha256.New()
	for _, p := range img.Sources {
		id, err := treeOf(p)
		if err != nil {
			return "", fmt.Errorf("image %s: source %s: %w", img.Name, p, err)
		}
		id = strings.TrimSpace(id)
		if id == "" {
			return "", fmt.Errorf("image %s: source %s: no git object", img.Name, p)
		}
		fmt.Fprintf(h, "%s %s\n", p, id)
	}
	return TagPrefix + hex.EncodeToString(h.Sum(nil))[:16], nil
}
