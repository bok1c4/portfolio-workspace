#!/bin/sh
# A Postgres with vector search that lives for the length of one command
# (platform SPEC R-060; contract C-011, rule C011-21; design-databases.md,
# task T-28). It holds no key of any environment.
#
#   sh platform/scripts/test-database.sh <command> [argument ...]
#
# Starts the pinned image with Docker, waits until it answers, runs the
# command with these variables set, and removes the container whatever the
# command's status was. The script ends with the command's status.
#
#   TEST_DATABASE_URL        an administrator's address on the loopback
#                            address, with a password made for this run
#   TEST_DATABASE_CONTAINER  the container's name, for `docker exec`
#
# The image is the same Postgres major version and the same `vector`
# version as the hosted databases (C011-2, C011-3). It is named by its
# digest, so a moved tag changes nothing; change IMAGE only together with
# C-011.
#
# Exit status 3 when Docker is missing or the database does not start: a
# caller in the gate must treat that as a failure, never as a skipped test.
set -eu

# pgvector/pgvector:0.8.7-pg18, read from Docker Hub on 2026-12-06.
IMAGE="pgvector/pgvector@sha256:38681dc6eaf55308e2a4c6de392d131652dcfac70e1263e35cd9b5ea3fe39782"

fail() {
	echo "test-database.sh: $1" >&2
	exit 3
}

[ $# -ge 1 ] || fail "usage: test-database.sh <command> [argument ...]"
command -v docker >/dev/null 2>&1 || fail "docker is not on the PATH"
docker info >/dev/null 2>&1 || fail "docker is installed but cannot be reached"

name="platform-test-db-$$-$(date +%s)"
# Letters and digits only: the password goes into an address unescaped.
password=$(head -c 1024 /dev/urandom | LC_ALL=C tr -dc 'A-Za-z0-9' | head -c 32)
[ ${#password} -ge 24 ] || fail "could not make a password"

cleanup() {
	docker rm -f "$name" >/dev/null 2>&1 || true
}
trap cleanup EXIT
trap 'exit 130' INT TERM

# The password reaches the container through the environment of `docker
# run`, read from this process's environment, never from a command line.
POSTGRES_PASSWORD="$password" docker run -d --name "$name" \
	-e POSTGRES_PASSWORD -p 127.0.0.1::5432 "$IMAGE" >/dev/null ||
	fail "the container did not start"

port=$(docker port "$name" 5432/tcp | head -n 1 | sed 's/.*://')
[ -n "$port" ] || fail "no port was published"

# The image starts Postgres once to set itself up, on a socket only, and
# then again for real; only the second start answers over TCP.
i=0
until docker exec "$name" pg_isready -q -h 127.0.0.1 -U postgres >/dev/null 2>&1; do
	i=$((i + 1))
	[ "$i" -lt 60 ] || fail "the database did not answer within 60 seconds"
	sleep 1
done

TEST_DATABASE_URL="postgresql://postgres:$password@127.0.0.1:$port/postgres"
TEST_DATABASE_CONTAINER="$name"
export TEST_DATABASE_URL TEST_DATABASE_CONTAINER

status=0
"$@" || status=$?
exit "$status"
