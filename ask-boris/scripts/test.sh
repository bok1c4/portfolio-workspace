#!/bin/sh
# ask-boris's test command (platform.yaml, `tests`; SPEC.md R-025). Run from
# anywhere; it works in the ask-boris/ folder. It stops at the first failing
# check.
#
#   1. builds a throwaway virtual environment holding: the packages
#      platform's library needs, at the exact versions and hashes of
#      ../evals/harness/requirements.lock, the same pins an eval run of this
#      project is installed with (contract C-005, rule C005-10); platform's
#      library from ../platform/lib/python (contract C-009, rule C009-1);
#      the packages the service imports, at the exact versions and hashes
#      of requirements.lock; the test tools, at the exact versions and hashes of
#      requirements-test.lock; this folder as a package
#   2. pytest, under ../platform/scripts/test-database.sh, which starts a
#      throwaway Postgres with vector search for the store's tests and
#      removes it afterwards (contract C-011, rule C011-21; docs/design.md,
#      S-43). It needs Docker; without it the tests fail, never skip
#   3. ruff check, and ruff format --check
#
# This folder and platform's library are copied to a temporary folder before
# anything is installed, so the installs leave nothing behind in the
# repository. platform.yaml is copied with this folder, because a test reads
# it.
#
# The tests use no key and no model. Platform's fakes listen on the loopback
# address, and the throwaway database on the loopback address of this
# machine; nothing else is reached. Installing does reach the package index,
# as platform's own test command does, and takes from it only packages whose
# hash a lock names.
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
# under their names (OPEN_QUESTIONS.md, OQ-050).
pip_install --no-index --no-deps --no-build-isolation "$tmp/platform-python"
pip_install --no-index --no-deps --no-build-isolation -e "$tmp/ask-boris"

# Platform's fake count store reads its schema and example limits from
# platform's store folder.
export PLATFORM_STORE_DIR="$repository/platform/store"
export PLATFORM_CONFIG_DIR="$repository/platform/config"
# One test cuts every Markdown file of the repository into passages.
export ASK_BORIS_REPOSITORY="$repository"

cd "$tmp/ask-boris"
echo "== pytest"
sh "$repository/platform/scripts/test-database.sh" "$tmp/venv/bin/python" -m pytest -q
echo "== ruff"
"$tmp/venv/bin/python" -m ruff check .
"$tmp/venv/bin/python" -m ruff format --check .
echo "== done"
