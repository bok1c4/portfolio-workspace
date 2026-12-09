package clustercheck

import (
	"crypto/sha256"
	"encoding/hex"
	"os"
	"path/filepath"
	"testing"
)

func TestR065VendoredManifestsMatchTheirChecksums(t *testing.T) {
	root := t.TempDir()
	dir := filepath.Join(root, "platform", "cluster", "apps", "x", "upstream")
	if err := os.MkdirAll(dir, 0o755); err != nil {
		t.Fatal(err)
	}
	body := []byte("kind: ConfigMap\n")
	_ = os.WriteFile(filepath.Join(dir, "m.yaml"), body, 0o644)
	sum := sha256.Sum256(body)
	list := hex.EncodeToString(sum[:]) + "  apps/x/upstream/m.yaml\n"
	_ = os.WriteFile(filepath.Join(root, "platform", "cluster", "vendor.sha256"), []byte(list), 0o644)
	if ps := CheckVendor(root); len(ps) != 0 {
		t.Fatalf("problems: %v", ps)
	}
	_ = os.WriteFile(filepath.Join(dir, "m.yaml"), []byte("kind: Secret\n"), 0o644)
	wantProblem(t, CheckVendor(root), "differs from its recorded SHA-256")
	_ = os.WriteFile(filepath.Join(root, "platform", "cluster", "vendor.sha256"), nil, 0o644)
	wantProblem(t, CheckVendor(root), "lists no file")
}
