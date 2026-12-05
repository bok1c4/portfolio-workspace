#!/bin/sh
# The test command of evals. Run from anywhere. The tests use the standard
# library only, so nothing is installed and no network is used.
set -eu

here=$(cd "$(dirname "$0")/.." && pwd)
cd "$here/harness"

py=
for candidate in python3 python; do
	if command -v "$candidate" >/dev/null 2>&1 &&
		"$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
		py=$candidate
		break
	fi
done
if [ -z "$py" ]; then
	echo "test.sh: Python 3.11 or newer is needed" >&2
	exit 1
fi

"$py" -m unittest discover -s tests -t .
