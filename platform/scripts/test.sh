#!/bin/sh
# platform's test command (platform.yaml, `tests`; R-004). Run from anywhere;
# it works in the platform/ folder. It stops at the first failing check.
#
#   1. gofmt -l prints nothing
#   2. go vet ./...
#   3. go test -count=1 ./... (includes the checks of gate.yml in
#      internal/gateworkflow)
#   3a. scripts/deploy-count-store_test.sh: the count store deploy script,
#      with its step 4 (T-16) rendered by a platformctl it builds,
#      against stub wrangler, curl and git; no network, no key, about two
#      seconds. Skipped, with a message, when bash or jq is missing.
#   3b. scripts/database-setup_test.sh under scripts/test-database.sh: the
#      database setup against a throwaway Postgres with vector search, from
#      a pinned image; no key. Skipped, with a message, when Docker cannot
#      be reached, except in CI (the variable CI is set), where that fails.
#   4. the Python suite in lib/python (pytest and ruff), in a throwaway
#      virtual environment. Skipped, with a message, when no Python 3.11 or
#      newer is on the PATH. When one is, installing its dev dependencies
#      must work: a broken install is a failure, never a skipped check.
#   5. the count store Worker in store/worker: `npm ci`, then `npm test`
#      (type check, then Vitest in Cloudflare's local runtime). Skipped, with
#      a message, when no Node.js 22.12 or newer (what wrangler 4 needs) is
#      on the PATH. When one is, the install must work, as for Python.
#   6. the reachability Worker in reachability/ (R-075, T-56): the same,
#      `npm ci` then `npm test`, under the same Node.js condition.
#
# The Python package and the store folder are copied to a temporary folder
# before anything is installed, so the installs leave nothing behind in the
# repository. The Python tests read schema.sql and the shared examples from
# the repository's store folder (PLATFORM_STORE_DIR), and the model configuration
# from its config folder (PLATFORM_CONFIG_DIR).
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

echo "== deploy script (count store)"
if command -v bash >/dev/null 2>&1 && command -v jq >/dev/null 2>&1; then
	bash scripts/deploy-count-store_test.sh
else
	echo "deploy script: bash or jq is not on the PATH; its tests are skipped"
fi

echo "== database setup (R-057 to R-060)"
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1 && command -v bash >/dev/null 2>&1; then
	sh scripts/test-database.sh bash scripts/database-setup_test.sh
elif [ -n "${CI:-}" ]; then
	echo "database setup: docker cannot be reached in CI; its tests must run there" >&2
	exit 1
else
	echo "database setup: docker cannot be reached; its tests are skipped"
fi

echo "== python"
py=
for candidate in python3 python; do
	if command -v "$candidate" >/dev/null 2>&1 &&
		"$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
		py=$candidate
		break
	fi
done
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT INT TERM

if [ -z "$py" ]; then
	echo "python: no Python 3.11 or newer on the PATH; the Python suite is skipped"
else
	cp -R lib/python "$tmp/python"
	find "$tmp/python" -name __pycache__ -type d -prune -exec rm -rf {} +
	"$py" -m venv "$tmp/venv"
	"$tmp/venv/bin/python" -m pip install --quiet --disable-pip-version-check -e "$tmp/python[dev]"
	(
		cd "$tmp/python"
		PLATFORM_STORE_DIR="$here/store" PLATFORM_CONFIG_DIR="$here/config" "$tmp/venv/bin/python" -m pytest -q
		"$tmp/venv/bin/python" -m ruff check .
	)
fi

echo "== node (count store Worker)"
if command -v node >/dev/null 2>&1 && command -v npm >/dev/null 2>&1 &&
	node -e 'const [a, b] = process.versions.node.split(".").map(Number); process.exit(a > 22 || (a === 22 && b >= 12) ? 0 : 1)' 2>/dev/null; then
	echo "node $(node --version), npm $(npm --version)"
	mkdir "$tmp/store"
	(cd store && tar --exclude=./worker/node_modules --exclude=./worker/.wrangler -cf - .) | (cd "$tmp/store" && tar -xf -)
	(
		cd "$tmp/store/worker"
		npm ci --no-audit --no-fund
		npm test
	)
	echo "== node (reachability Worker)"
	mkdir "$tmp/reachability"
	(cd reachability && tar --exclude=./node_modules --exclude=./.wrangler -cf - .) | (cd "$tmp/reachability" && tar -xf -)
	(
		cd "$tmp/reachability"
		npm ci --no-audit --no-fund
		npm test
	)
else
	echo "node: no Node.js 22.12 or newer on the PATH; the Workers' tests are skipped"
fi
echo "== done"
