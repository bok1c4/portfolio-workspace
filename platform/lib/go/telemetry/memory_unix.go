//go:build linux || darwin || freebsd || netbsd || openbsd

package telemetry

import (
	"runtime"
	"syscall"
)

// peakMemoryBytes: the process's highest resident memory since it started, from
// getrusage (C002-17). ru_maxrss is in kibibytes on Linux and the BSDs and in
// bytes on macOS, so the value is multiplied by 1024 except on macOS.
func peakMemoryBytes() (int64, bool) {
	var ru syscall.Rusage
	if err := syscall.Getrusage(syscall.RUSAGE_SELF, &ru); err != nil {
		return 0, false
	}
	v := int64(ru.Maxrss)
	if runtime.GOOS != "darwin" {
		v *= 1024
	}
	return v, true
}
