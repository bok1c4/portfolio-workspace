#!/bin/sh
# doc-intake's test command (platform.yaml, `tests`; docs/design.md, "Test
# strategy", task T-01). Run from anywhere; it works in the doc-intake/
# folder. It stops at the first failing check.
#
#   1. builds a throwaway virtual environment holding: the packages
#      platform's library needs, at the exact versions and hashes of
#      ../evals/harness/requirements.lock (contract C-005, rule C005-10);
#      platform's library from ../platform/lib/python (contract C-009, rule
#      C009-1); the packages the service imports, at the exact versions and
#      hashes of requirements.lock, once a task adds one; the test tools, at
#      the exact versions and hashes of requirements-test.lock; this folder
#      as a package
#   2. pytest
#   3. ruff check, and ruff format --check
#
# This folder and platform's library are copied to a temporary folder before
# anything is installed, so the installs leave nothing behind in the
# repository.
#
# The tests use no key, no model and no database. Platform's fakes of the
# gateway and the count store listen on the loopback address; nothing else
# is reached but the package index while installing, and only packages
# whose hashes a lock names are taken from it.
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
	# A missing Python is a failure: skipping would pass with nothing checked.
	echo "doc-intake tests: no Python 3.12 or newer on the PATH" >&2
	exit 1
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT INT TERM

mkdir "$tmp/doc-intake"
tar --exclude=./.venv --exclude='*/__pycache__' --exclude=./.pytest_cache --exclude=./.ruff_cache -cf - . |
	(cd "$tmp/doc-intake" && tar -xf -)

repository=$(cd "$here/.." && pwd)
cp -R "$repository/platform/lib/python" "$tmp/platform-python"
find "$tmp/platform-python" -name __pycache__ -type d -prune -exec rm -rf {} +

pip_install() {
	"$tmp/venv/bin/python" -m pip install --quiet --disable-pip-version-check "$@"
}

"$py" -m venv "$tmp/venv"
pip_install --require-hashes --only-binary :all: -r "$repository/evals/harness/requirements.lock"
if [ -f "$here/requirements.lock" ]; then
	pip_install --require-hashes --only-binary :all: -r "$here/requirements.lock"
fi
pip_install --require-hashes --only-binary :all: -r "$here/requirements-test.lock"
# The two local folders are built with the setuptools of the harness's lock
# and are never looked up on the package index, so nothing can be fetched
# under their names.
pip_install --no-index --no-deps --no-build-isolation "$tmp/platform-python"
pip_install --no-index --no-deps --no-build-isolation -e "$tmp/doc-intake"

# Platform's fakes of the count store and the gateway (C-009,
# "Conformance") read the store's schema and example limits from
# platform's folders.
export PLATFORM_STORE_DIR="$repository/platform/store"
export PLATFORM_CONFIG_DIR="$repository/platform/config"

cd "$tmp/doc-intake"
echo "== pytest"
"$tmp/venv/bin/python" -m pytest -q
echo "== ruff"
"$tmp/venv/bin/python" -m ruff check .
"$tmp/venv/bin/python" -m ruff format --check .
echo "== done"
