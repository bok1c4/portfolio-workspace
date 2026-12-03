//go:build !linux

package telemetry

import "testing"

func fullBacklogAddr(t *testing.T) string {
	t.Helper()
	t.Skip("a full accept queue can only be made on Linux here")
	return ""
}
