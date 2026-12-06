#!/bin/sh
# Creates one project's schema and two roles in one database (platform SPEC
# R-057, R-058, R-059; contract C-011; docs/design-databases.md, task T-27).
# Run by the owner, on the owner's machine. Everything is said in
# database_setup.py, which this starts.
#
#   sh platform/scripts/database-setup.sh <environment> <project> [--rotate]
set -eu
here=$(cd "$(dirname "$0")" && pwd)
command -v python3 >/dev/null 2>&1 || {
	echo "database-setup.sh: python3 is not on the PATH" >&2
	exit 3
}
exec python3 -I "$here/database_setup.py" "$@"
