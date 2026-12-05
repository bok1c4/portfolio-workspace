#!/bin/sh
# What a project writes as the `evals` command of its platform.yaml
# (contract C-005, rule C005-10):
#
#   evals: sh ../evals/bin/run-evals.sh <path to the eval set file>
#
# It starts the harness in an environment that was built beforehand, in a
# step that holds no key, and whose folder EVALS_VENV names. It installs
# nothing itself: a missing environment is an error, so a forgotten install
# step can never turn into an install beside the keys (evals/docs/design.md,
# "Spelling left to the design by C-005").
#
# Its exit status is the harness's (C005-11): 0 passed, 1 failed, 2 did not
# finish, 3 refused, 4 the harness failed.
set -u

if [ "$#" -lt 1 ]; then
	echo "run-evals.sh: an eval set file is needed" >&2
	exit 4
fi

if [ -z "${EVALS_VENV:-}" ]; then
	echo "run-evals.sh: EVALS_VENV is not set; nothing is installed here" >&2
	exit 4
fi

python="$EVALS_VENV/bin/python"
if [ ! -x "$python" ]; then
	echo "run-evals.sh: no python in the environment EVALS_VENV names" >&2
	exit 4
fi

exec "$python" -m portfolio_evals run "$@"
