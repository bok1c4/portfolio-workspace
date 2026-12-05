#!/bin/sh
# Builds the environment the harness runs in. It holds no key and must run
# in a step that holds none (evals/docs/design.md, "Spelling left to the
# design by C-005"); bin/run-evals.sh then runs in it and installs nothing.
#
#   EVALS_VENV=<folder> sh evals/bin/install.sh [<project folder>]
#
# Two installs:
#   1. The pinned packages of harness/requirements.lock and, when the
#      project has one, of its own requirements.lock (C005-10), from the
#      public package index, hash-checked, built packages only. The two
#      files are compared first: a package in both must be at the same
#      version, with no hash the harness's file does not list.
#   2. Platform's library, the harness and, when given, the project's own
#      package: folders of this repository, installed with no dependency
#      lookup and no network. They are copied into the environment first,
#      because a build writes into the folder it builds and nothing in the
#      repository may be written to.
#
# EVALS_PYTHON names the Python to build with (default python3; 3.11 or
# newer). Exit status 4 when it cannot start; a failed install fails it.
set -eu

fail() {
	echo "install.sh: $1" >&2
	exit 4
}

[ -n "${EVALS_VENV:-}" ] || fail "EVALS_VENV is not set: it names the folder the environment is built in"

here=$(cd "$(dirname "$0")/.." && pwd)
repository=$(cd "$here/.." && pwd)
python=${EVALS_PYTHON:-python3}
project=${1:-}

command -v "$python" >/dev/null 2>&1 || fail "no $python on the PATH"
"$python" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' ||
	fail "Python 3.11 or newer is needed"

if [ -n "$project" ]; then
	[ -d "$project" ] || fail "the project folder does not exist"
	[ -f "$project/pyproject.toml" ] ||
		fail "the project is not installable as a Python package: no pyproject.toml (C005-10)"
fi

# A project's pins are held against the harness's before anything is
# installed (C005-10): for a package in both, the same version and no hash
# the harness's file does not list. The installer itself would check only
# the hashes of the file named first and ignore the other entry silently.
if [ -n "$project" ] && [ -f "$project/requirements.lock" ]; then
	PYTHONPATH="$here/harness" "$python" -m portfolio_evals.locks \
		"$here/harness/requirements.lock" "$project/requirements.lock" ||
		fail "the project's requirements.lock does not agree with the harness's (C005-10)"
fi

"$python" -m venv "$EVALS_VENV"
venv_python="$EVALS_VENV/bin/python"

# 1. Pinned, hash-checked, built packages only: the harness's pins and the
#    project's own, in one install.
if [ -n "$project" ] && [ -f "$project/requirements.lock" ]; then
	"$venv_python" -m pip install --quiet --disable-pip-version-check \
		--require-hashes --only-binary :all: \
		-r "$here/harness/requirements.lock" -r "$project/requirements.lock"
else
	"$venv_python" -m pip install --quiet --disable-pip-version-check \
		--require-hashes --only-binary :all: -r "$here/harness/requirements.lock"
fi

# 2. The folders of this repository, from copies, with no network.
src="$EVALS_VENV/src"
rm -rf "$src"
mkdir -p "$src"
copy() {
	cp -R "$1" "$2"
	find "$2" \( -name __pycache__ -o -name '*.egg-info' -o -name build \) -type d -prune \
		-exec rm -rf {} +
}
copy "$repository/platform/lib/python" "$src/platform-library"
copy "$here/harness" "$src/harness"
folders="$src/platform-library $src/harness"
if [ -n "$project" ]; then
	copy "$project" "$src/project"
	folders="$folders $src/project"
fi
# shellcheck disable=SC2086 # a list of paths made here, with no spaces
"$venv_python" -m pip install --quiet --disable-pip-version-check \
	--no-index --no-deps --no-build-isolation $folders

echo "install.sh: the environment is in $EVALS_VENV"
