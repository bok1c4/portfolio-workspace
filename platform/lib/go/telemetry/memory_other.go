//go:build !(linux || darwin || freebsd || netbsd || openbsd)

package telemetry

// peakMemoryBytes: no figure from the operating system here, so none is sent.
func peakMemoryBytes() (int64, bool) { return 0, false }
