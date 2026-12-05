#!/bin/sh
# ask-boris's test command (platform.yaml, `tests`; SPEC.md R-025). Run from
# anywhere; it works in the ask-boris/ folder. It stops at the first failing
# check.
#
#   1. installs this folder as a package, with its dev dependencies, into a
#      throwaway virtual environment
#   2. pytest
#   3. ruff check, and ruff format --check
#
# The folder is copied to a temporary one before anything is installed, so
# the install leaves nothing behind in the repository. platform.yaml is
# copied with it, because a test reads it.
#
# The tests use no key, no model and no network. Installing the dev
# dependencies does reach the package index, as platform's own test command
# does.
set -eu

here=$(cd "$(dirname "$0")/.." && pwd)
cd "$here"

py=""
for candidate in python3.12 python3.13 python3.14 python3; do
	if command -v "$candidate" >/dev/null 2>&1 &&
		"$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null; then
		py=$candidate
		break
	fi
done
if [ -z "$py" ]; then
	# Unlike platform's script, a missing Python is a failure here: this
	# project has no other tests, so skipping would pass with nothing checked.
	echo "ask-boris tests: no Python 3.12 or newer on the PATH" >&2
	exit 1
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT INT TERM

mkdir "$tmp/ask-boris"
tar --exclude=./.venv --exclude='*/__pycache__' --exclude=./.pytest_cache --exclude=./.ruff_cache -cf - . |
	(cd "$tmp/ask-boris" && tar -xf -)

"$py" -m venv "$tmp/venv"
"$tmp/venv/bin/python" -m pip install --quiet --disable-pip-version-check -e "$tmp/ask-boris[dev]"

cd "$tmp/ask-boris"
echo "== pytest"
"$tmp/venv/bin/python" -m pytest -q
echo "== ruff"
"$tmp/venv/bin/python" -m ruff check .
"$tmp/venv/bin/python" -m ruff format --check .
echo "== done"
