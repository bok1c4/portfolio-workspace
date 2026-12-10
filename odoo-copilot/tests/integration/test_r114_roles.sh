#!/bin/sh
# T-03, R-114: exercise the ADR-0004 roles on a disposable Odoo template.
#
# Not run by scripts/test.sh or the gate yet: it needs Docker and pulls the
# two pinned images. Until a task wires it into CI (OQ-039), a pass is
# one-time evidence, recorded in STATUS.md with the images' digests. Run it
# from anywhere with: sh tests/integration/test_r114_roles.sh
set -eu

fixture=portfolio-t03-$$
odoo_image=docker.io/library/odoo:20.0@sha256:e5237d11009d07400a451d4365ace39a6a3dec78d97a4d6ba10fa94ade893548
# The image C-008 names for the cluster (platform OQ-090): Postgres 16.16
# with pgvector 0.8.7.
postgres_image=docker.io/pgvector/pgvector:0.8.7-pg16@sha256:484e838076e04939d27d3e176e91c86eea96236126023be8d3059761122e579f

cleanup() {
    docker rm -fv "$fixture-db" "$fixture-init" "$fixture-odoo" >/dev/null 2>&1 || :
    docker network rm "$fixture" >/dev/null 2>&1 || :
}

docker network create --internal "$fixture" >/dev/null
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

# Only the isolated Docker network can reach this disposable database.
docker run -d --name "$fixture-db" --network "$fixture" --network-alias db \
    -e POSTGRES_PASSWORD=synthetic-fixture-only "$postgres_image" >/dev/null
db() {
    role=$1
    shift
    docker exec -e PGPASSWORD=synthetic-fixture-only "$fixture-db" \
        psql -h 127.0.0.1 -U "$role" -X -v ON_ERROR_STOP=1 "$@"
}

for attempt in $(seq 1 30); do
    if db postgres -d postgres -Atqc 'SELECT 1'; then
        break
    fi
    sleep 1
done

db postgres -d postgres \
    -c "CREATE ROLE odoo LOGIN PASSWORD 'synthetic-fixture-only'" \
    -c "CREATE ROLE reset_job LOGIN CREATEDB PASSWORD 'synthetic-fixture-only'" \
    -c 'GRANT pg_signal_backend TO reset_job' \
    -c 'CREATE DATABASE oc_demo_template OWNER odoo'

run_odoo() {
    docker run --network "$fixture" -e HOST=db -e USER=odoo \
        -e PASSWORD=synthetic-fixture-only "$@"
}

run_odoo --name "$fixture-init" "$odoo_image" odoo \
    -d oc_demo_template -i base --without-demo=True --stop-after-init --no-http --log-level=warn
db postgres -d oc_demo_template -c 'ALTER SCHEMA public OWNER TO odoo'
db postgres -d postgres -c 'ALTER DATABASE oc_demo_template IS_TEMPLATE true'

db reset_job -d postgres \
    -c 'CREATE DATABASE oc_demo TEMPLATE oc_demo_template OWNER reset_job' \
    -c 'GRANT CONNECT, CREATE, TEMPORARY ON DATABASE oc_demo TO odoo'

test "$(db odoo -d oc_demo -Atqc "
    SELECT pg_get_userbyid(datdba)
    FROM pg_database WHERE datname = current_database()")" = reset_job
test "$(db odoo -d oc_demo -Atqc "
    SELECT tableowner FROM pg_tables WHERE schemaname = 'public' AND tablename = 'res_partner'
")" = odoo

test "$(db odoo -d oc_demo -Atqc "
    SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = 'public'
")" = odoo

run_odoo -d --name "$fixture-odoo" "$odoo_image" odoo --no-database-list -d oc_demo >/dev/null
probe() {
    docker exec "$fixture-odoo" python3 -c '
import json
from urllib.request import ProxyHandler, build_opener

open_local = build_opener(ProxyHandler({})).open
with open_local("http://127.0.0.1:8069/web/version", timeout=2) as response:
    assert json.load(response)["version_info"][:2] == [20, 0]
with open_local("http://127.0.0.1:8069/web/login?db=oc_demo", timeout=2) as response:
    assert response.status == 200
    assert response.getheader("Content-Type").startswith("text/html")
'
}

for attempt in $(seq 1 30); do
    if probe >/dev/null 2>&1; then
        break
    fi
    sleep 1
done
if ! probe; then
    docker logs --tail 35 "$fixture-odoo" >&2
    exit 1
fi
echo 'PASS R-114: Odoo 20.0 serves the database while reset_job owns it'

assert_denied() {
    if output=$(db reset_job -d oc_demo -v VERBOSITY=verbose -c "$1" 2>&1); then
        echo 'FAIL R-114: reset role changed an Odoo table' >&2
        exit 1
    fi
    case "$output" in
        *42501*) ;;
        *) printf '%s\n' "$output" >&2; exit 1 ;;
    esac
}

assert_denied 'ALTER TABLE public.res_partner ADD COLUMN fixture_forbidden integer'
assert_denied 'UPDATE public.res_partner SET active = false WHERE false'
assert_denied 'INSERT INTO public.res_partner DEFAULT VALUES'
assert_denied 'DELETE FROM public.res_partner WHERE false'
assert_denied 'TRUNCATE public.res_partner'
assert_denied 'DROP TABLE public.res_partner'
echo 'PASS R-114: reset role receives insufficient privilege for table DDL and DML'

# ADR-0004 and C-008: the reset role is no member of Odoo's role, and no
# superuser, so nothing above was refused only by chance of grants.
test "$(db postgres -d postgres -Atqc "SELECT pg_has_role('reset_job', 'odoo', 'member')")" = f
test "$(db postgres -d postgres -Atqc "SELECT rolsuper FROM pg_roles WHERE rolname = 'reset_job'")" = f
echo 'PASS R-114: reset role is neither a member of odoo nor a superuser'

db reset_job -d postgres -c 'DROP DATABASE oc_demo WITH (FORCE)'
echo 'PASS R-114: reset role can force-drop its database'
