#!/bin/sh
# The test command of evals. Run from anywhere. Two stages:
#
#   1. The tests in harness/tests/ that use the standard library only: no
#      install, no network.
#   2. The tests in harness/tests_on_fakes/, which go through platform's
#      library on platform's fakes. They need the environment
#      bin/install.sh builds. EVALS_VENV names one that exists already;
#      without it one is built in a temporary folder, which downloads the
#      pinned packages. A broken install is a failure, never a skipped
#      stage. The tests themselves use no key and reach nothing beyond this
#      machine.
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

echo "== standard library only"
# -S: no installed package can be imported, so a test here that needs one
# fails on every machine, as it does in the gate, and not only where the
# package happens to be missing.
"$py" -S -m unittest discover -s tests -t . -p 'test_*.py'

echo "== through platform's library, on its fakes"
if [ -z "${EVALS_VENV:-}" ]; then
	tmp=$(mktemp -d)
	trap 'rm -rf "$tmp"' EXIT INT TERM
	EVALS_VENV="$tmp/venv"
	export EVALS_VENV
	EVALS_PYTHON="$py" sh "$here/bin/install.sh"
fi
"$EVALS_VENV/bin/python" -m unittest discover -s tests_on_fakes -t . -p 'test_*.py'
