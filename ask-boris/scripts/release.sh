#!/bin/sh
# ask-boris's release command (platform.yaml, `release`; design task T-21,
# docs/design.md, "The release command"; S-68).
#
# Platform's release job runs it from this folder, in production, after the
# eval run passed and before the version serves (platform R-083, ADR-0010).
# It runs `python -m ask_boris.release` from the environment the job builds
# with `evals/bin/install.sh ask-boris`, named by EVALS_VENV, as the eval
# run does. Exit status: the module's (0 done, 1 failed, 2 not started), or
# 2 when EVALS_VENV is not set.
set -eu

if [ -z "${EVALS_VENV:-}" ]; then
	echo "release.sh: EVALS_VENV is not set: it names the environment evals/bin/install.sh built" >&2
	exit 2
fi

exec "$EVALS_VENV/bin/python" -m ask_boris.release
