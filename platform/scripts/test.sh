#!/bin/sh
# platform's test command (platform.yaml, `tests`; R-004). Run from anywhere;
# it works in the platform/ folder. It stops at the first failing check.
#
#   1. gofmt -l prints nothing
#   2. go vet ./...
#   3. go test -count=1 ./...
#   4. the Python suite in lib/python (pytest and ruff), in a throwaway
#      virtual environment. Skipped, with a message, when no Python 3.11 or
#      newer is on the PATH. When one is, installing its dev dependencies
#      must work: a broken install is a failure, never a skipped check.
#
# The Python package is copied to a temporary folder before it is installed
# in editable mode, so the install leaves nothing behind in the repository.
set -eu

here=$(cd "$(dirname "$0")/.." && pwd)
cd "$here"

echo "== gofmt"
unformatted=$(gofmt -l .)
if [ -n "$unformatted" ]; then
	echo "gofmt: these files are not formatted:" >&2
	echo "$unformatted" >&2
	exit 1
fi

echo "== go vet"
go vet ./...

echo "== go test"
go test -count=1 ./...

echo "== python"
py=
for candidate in python3 python; do
	if command -v "$candidate" >/dev/null 2>&1 &&
		"$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
		py=$candidate
		break
	fi
done
if [ -z "$py" ]; then
	echo "python: no Python 3.11 or newer on the PATH; the Python suite is skipped"
	exit 0
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT INT TERM
cp -R lib/python "$tmp/python"
find "$tmp/python" -name __pycache__ -type d -prune -exec rm -rf {} +
"$py" -m venv "$tmp/venv"
"$tmp/venv/bin/python" -m pip install --quiet --disable-pip-version-check -e "$tmp/python[dev]"
cd "$tmp/python"
"$tmp/venv/bin/python" -m pytest -q
"$tmp/venv/bin/python" -m ruff check .
echo "== done"
