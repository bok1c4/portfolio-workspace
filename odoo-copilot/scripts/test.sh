#!/bin/sh
# odoo-copilot's test command (platform.yaml, `tests`; docs/design.md, "Test
# strategy", task T-01). Run from anywhere; it works in the odoo-copilot/
# folder. It stops at the first failing check.
#
#   1. builds a throwaway virtual environment holding: the packages
#      platform's library needs, at the exact versions and hashes of
#      ../evals/harness/requirements.lock (contract C-005, rule C005-10);
#      platform's library from ../platform/lib/python (contract C-009, rule
#      C009-1); the packages the service and the reset job import, at the
#      exact versions and hashes of requirements.lock; the test tools, at the
#      exact versions and hashes of requirements-test.lock; this folder as a
#      package
#   2. pytest, under ../platform/scripts/test-database.sh, which starts a
#      throwaway Postgres for the reset command's tests and removes it
#      afterwards (contract C-011, rule C011-21). It needs Docker; without it
#      the tests fail, never skip
#   3. ruff check, and ruff format --check
#
# This folder and platform's library are copied to a temporary folder before
# anything is installed, so the installs leave nothing behind in the
# repository.
#
# The default run uses the loopback fake JSON-2 server and a throwaway
# Postgres, and requires no model or API key.
# See STATUS.md for the opt-in Odoo 20.0 probes. Installation only takes
# packages whose hashes a lock names.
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
	echo "odoo-copilot tests: no Python 3.12 or newer on the PATH" >&2
	exit 1
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT INT TERM

mkdir "$tmp/odoo-copilot"
tar --exclude=./.venv --exclude='*/__pycache__' --exclude=./.pytest_cache --exclude=./.ruff_cache -cf - . |
	(cd "$tmp/odoo-copilot" && tar -xf -)

repository=$(cd "$here/.." && pwd)
cp -R "$repository/platform/lib/python" "$tmp/platform-python"
find "$tmp/platform-python" -name __pycache__ -type d -prune -exec rm -rf {} +

pip_install() {
	"$tmp/venv/bin/python" -m pip install --quiet --disable-pip-version-check "$@"
}

"$py" -m venv "$tmp/venv"
pip_install --require-hashes --only-binary :all: -r "$repository/evals/harness/requirements.lock"
pip_install --require-hashes --only-binary :all: -r "$here/requirements.lock"
pip_install --require-hashes --only-binary :all: -r "$here/requirements-test.lock"
# The two local folders are built with the setuptools of the harness's lock
# and are never looked up on the package index, so nothing can be fetched
# under their names.
pip_install --no-index --no-deps --no-build-isolation "$tmp/platform-python"
pip_install --no-index --no-deps --no-build-isolation -e "$tmp/odoo-copilot"


cd "$tmp/odoo-copilot"
echo "== pytest"
sh "$repository/platform/scripts/test-database.sh" "$tmp/venv/bin/python" -m pytest -q
echo "== ruff"
"$tmp/venv/bin/python" -m ruff check .
"$tmp/venv/bin/python" -m ruff format --check .
echo "== done"
