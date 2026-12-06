#!/bin/bash
# Tests of database-setup.sh and database-setup.sql against a real Postgres
# with vector search (platform SPEC R-057, R-058, R-059, R-060; contract
# C-011, rules C011-3 to C011-8). Run under test-database.sh, which gives
# TEST_DATABASE_URL and TEST_DATABASE_CONTAINER:
#
#   sh platform/scripts/test-database.sh bash platform/scripts/database-setup_test.sh
#
# No key of any environment, no network beyond the loopback address.
#
#   R-057  a row with a vector of 1,024 numbers is kept and the nearest
#          rows come back in order; one project cannot read another's tables
#   R-058  the serving role cannot create, alter or drop, nor read a table
#          it was not allowed; the writer role cannot create a role or a
#          database, nor touch another project's tables; neither role
#          administers anything
#   R-059  the two addresses are written only to the secrets file, readable
#          by the owner only, and are printed nowhere
#   R-060  all of it runs on the throwaway database
set -eu
set -o pipefail

here=$(cd "$(dirname "$0")" && pwd)
: "${TEST_DATABASE_URL:?run this under test-database.sh}"
: "${TEST_DATABASE_CONTAINER:?run this under test-database.sh}"

# The administrator of a hosted database is not a superuser: it may create
# roles and it owns its database, and no more. The tests run the setup as
# such a role, in a database of its own, so that what a superuser may do
# without asking is not mistaken for what the setup may do on Neon (the
# first run on Neon, 2026-12-06, failed where a superuser had passed). The
# extension is put there by the superuser first, as the host does.
super_url=$TEST_DATABASE_URL
admin_password=$(head -c 1024 /dev/urandom | LC_ALL=C tr -dc 'A-Za-z0-9' | head -c 32)
port=$(echo "$super_url" | sed 's|.*:\([0-9]*\)/postgres$|\1|')
admin_url="postgresql://hosted_admin:$admin_password@127.0.0.1:$port/portfolio"
PGPASSWORD=$(echo "$super_url" | sed 's|^postgresql://[^:]*:\([^@]*\)@.*|\1|') ADMIN_PASSWORD="$admin_password" \
	docker exec -i -e PGPASSWORD -e ADMIN_PASSWORD "$TEST_DATABASE_CONTAINER" \
	psql -X -q -h 127.0.0.1 -U postgres -d postgres -v ON_ERROR_STOP=1 -f - <<'SQL'
\getenv admin_password ADMIN_PASSWORD
create role hosted_admin login createrole nosuperuser password :'admin_password';
create database portfolio owner hosted_admin;
\connect portfolio
create extension vector;
SQL

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
secrets="$tmp/secrets.txt"
failures=0

ok() { echo "ok    $1"; }
bad() {
	echo "FAIL  $1" >&2
	failures=$((failures + 1))
}

setup() { # setup <project> [--rotate]; output in $tmp/out
	DATABASE_ADMIN_URL="$admin_url" LOCAL_SECRETS_FILE="$secrets" \
		sh "$here/database-setup.sh" test "$@" >"$tmp/out" 2>&1
}

# The address written for a name, newest first.
address() { grep "^$1 (test)=" "$secrets" | tail -n 1 | cut -d= -f2-; }

# q <address> <sql>: run one statement as that address, inside the
# container, so no psql is needed here. Prints the answer; status is psql's.
# It connects to the container's own network address, not its loopback
# address: the image trusts loopback connections without a password, and
# these tests must prove that a password is checked.
q() {
	local url=$1 sql=$2 user password
	user=$(echo "$url" | sed 's|^postgresql://\([^:]*\):.*|\1|')
	password=$(echo "$url" | sed 's|^postgresql://[^:]*:\([^@]*\)@.*|\1|')
	PGUSER="$user" PGPASSWORD="$password" SQL="$sql" \
		docker exec -i -e PGUSER -e PGPASSWORD -e SQL "$TEST_DATABASE_CONTAINER" \
		sh -c 'psql -X -h "$(hostname -i)" -d portfolio -At -v ON_ERROR_STOP=1 -c "$SQL"' 2>&1
}
works() { # works <name> <address> <sql>
	if q "$2" "$3" >"$tmp/q" 2>&1; then ok "$1"; else
		bad "$1: $(tr '\n' ' ' <"$tmp/q")"
	fi
}
refused() { # refused <name> <address> <sql>
	if q "$2" "$3" >"$tmp/q" 2>&1; then bad "$1: was allowed"; else ok "$1"; fi
}

# --- first run -----------------------------------------------------------
if setup demo-one && setup demo-two; then ok "R-057 setup runs for two projects"; else
	bad "setup failed: $(cat "$tmp/out")"
	exit 1
fi
[ "$(stat -c %a "$secrets")" = 600 ] && ok "R-059 the secrets file is readable by the owner only" ||
	bad "R-059 the secrets file has mode $(stat -c %a "$secrets")"
grep -q "^DEMO_ONE_DATABASE_URL_TEST (test)=postgresql://demo_one_serving:" "$secrets" &&
	grep -q "^DEMO_ONE_DATABASE_WRITER_URL_TEST (test)=postgresql://demo_one_writer:" "$secrets" &&
	ok "R-059 each address is written under its secret name, ending in the environment" ||
	bad "R-059 the names in the secrets file are not as designed"
[ "$(wc -l <"$secrets")" = 4 ] && ok "R-059 two addresses for each project" ||
	bad "R-059 expected 4 lines, got $(wc -l <"$secrets")"
if grep -q "postgresql://" "$tmp/out"; then bad "R-059 an address was printed"; else
	ok "R-059 no address is printed"
fi

one_w=$(address DEMO_ONE_DATABASE_WRITER_URL_TEST)
one_s=$(address DEMO_ONE_DATABASE_URL_TEST)
two_w=$(address DEMO_TWO_DATABASE_WRITER_URL_TEST)
two_s=$(address DEMO_TWO_DATABASE_URL_TEST)

# --- second run changes nothing ------------------------------------------
before=$(sha256sum <"$secrets")
if setup demo-one && [ "$(sha256sum <"$secrets")" = "$before" ] &&
	grep -q "no password was changed" "$tmp/out"; then
	ok "R-057 a second run changes nothing and writes nothing"
else
	bad "a second run changed something: $(cat "$tmp/out")"
fi
works "R-058 the first passwords still work after a second run" "$one_w" "select 1"
wrong=$(echo "$one_w" | sed 's|^\(postgresql://[^:]*:\)[^@]*@|\1not-the-password@|')
refused "R-059 a wrong password is refused" "$wrong" "select 1"

# --- what the writer role can do (R-057, R-058) --------------------------
works "R-057 the writer role keeps a vector of 1,024 numbers" "$one_w" "
	create table passages (id int primary key, embedding vector(1024));
	create table hidden (id int);
	insert into passages
	  select i, array_fill((i)::real, array[1024])::vector from generate_series(1, 5) i;
	grant select on passages to demo_one_serving;"
works "C011-5 the writer role's tables land in its own schema" "$one_w" \
	"select 1/count(*) from pg_tables where schemaname = 'demo_one' and tablename = 'passages'"
works "R-057 the second project makes its own table" "$two_w" "create table notes (id int)"

# --- what the serving role can do ----------------------------------------
nearest=$(q "$one_s" "select string_agg(id::text, ',' order by d) from (
	select id, embedding <-> array_fill(4.2::real, array[1024])::vector as d
	from passages order by d limit 3) t" || true)
[ "$nearest" = "4,5,3" ] && ok "R-057 the nearest rows come back in order of distance" ||
	bad "R-057 nearest rows: got '$nearest', want 4,5,3"
refused "R-058 the serving role cannot read a table it was not allowed" "$one_s" "select * from hidden"
refused "R-058 the serving role cannot write without a grant" "$one_s" "insert into passages (id) values (9)"
refused "R-058 the serving role cannot create a table" "$one_s" "create table x (id int)"
refused "R-058 the serving role cannot create in public" "$one_s" "create table public.x (id int)"
refused "R-058 the serving role cannot alter a table" "$one_s" "alter table passages add column y int"
refused "R-058 the serving role cannot drop a table" "$one_s" "drop table passages"
refused "R-058 the serving role cannot create a role" "$one_s" "create role intruder"

# --- what the writer role cannot do --------------------------------------
refused "R-058 the writer role cannot create a role" "$one_w" "create role intruder"
refused "R-058 the writer role cannot create a database" "$one_w" "create database intruder"
refused "R-058 the writer role cannot create in public" "$one_w" "create table public.x (id int)"
refused "R-057 one project's writer cannot read another's table" "$one_w" "select * from demo_two.notes"
refused "R-057 one project's writer cannot change another's schema" "$one_w" "create table demo_two.x (id int)"
refused "R-057 one project's serving role cannot read another's table" "$one_s" "select * from demo_two.notes"
refused "R-057 the other way round too" "$two_s" "select * from demo_one.passages"

# --- the catalogue (C011-7) ----------------------------------------------
flags=$(q "$admin_url" "select count(*) from pg_roles
	where rolname like 'demo\_%' and (rolsuper or rolcreatedb or rolcreaterole
	or rolreplication or rolbypassrls)")
[ "$flags" = 0 ] && ok "R-058 neither role administers anything" ||
	bad "R-058 $flags roles hold an administrator's right"
owner=$(q "$admin_url" "select pg_get_userbyid(nspowner) from pg_namespace where nspname = 'demo_one'")
[ "$owner" = demo_one_writer ] && ok "C011-4 the writer role owns the schema" ||
	bad "C011-4 the schema's owner is '$owner'"

# --- a run that stopped half way (as the first run on Neon did) -----------
# Both roles exist and their passwords were never handed out: a plain run
# writes nothing, and --rotate brings them to a known state.
q "$admin_url" "create role demo_half_writer login; create role demo_half_serving login" >/dev/null
if setup demo-half && grep -q "no password was changed" "$tmp/out" &&
	! grep -q "^DEMO_HALF" "$secrets"; then
	ok "R-059 roles left by a broken run get no address without --rotate"
else
	bad "a half-made project: $(cat "$tmp/out")"
fi
if setup demo-half --rotate; then
	works "R-058 --rotate finishes a half-made project" "$(address DEMO_HALF_DATABASE_WRITER_URL_TEST)" \
		"create table t (id int); grant select on t to demo_half_serving"
	works "R-058 its serving role reads what it was granted" "$(address DEMO_HALF_DATABASE_URL_TEST)" "select count(*) from t"
else
	bad "--rotate on a half-made project failed: $(cat "$tmp/out")"
fi

# --- rotation ------------------------------------------------------------
if setup demo-one --rotate; then
	new_w=$(address DEMO_ONE_DATABASE_WRITER_URL_TEST)
	[ "$new_w" != "$one_w" ] && ok "R-059 --rotate writes new addresses" || bad "--rotate wrote the same address"
	refused "R-059 the old password is refused after --rotate" "$one_w" "select 1"
	works "R-059 the new password works, and the tables are still there" "$new_w" "select count(*) from passages"
else
	bad "--rotate failed: $(cat "$tmp/out")"
fi

# --- the addresses for a hosted database (C011-8, C011-9) -----------------
if python3 -I - "$here" <<'PY'; then ok "C011-8 pooled and direct addresses for a hosted database"; else bad "C011-8 addresses"; fi
import sys
sys.path.insert(0, sys.argv[1])
import database_setup as d
host = "ep-cool-name-123456.eu-central-1.aws.neon.tech"
pooled = "ep-cool-name-123456-pooler.eu-central-1.aws.neon.tech"
assert d.pooled_host(host) == pooled
assert d.pooled_host(pooled) == pooled
assert d.direct_host(pooled) == host
assert d.pooled_host("127.0.0.1") == "127.0.0.1"
admin = d.parse_admin(f"postgresql://owner:p%40ss@{pooled}/portfolio")
assert admin["host"] == host and admin["password"] == "p@ss" and admin["port"] == "5432"
url = d.address("x_serving", "abc", d.pooled_host(admin["host"]), admin)
assert url == f"postgresql://x_serving:abc@{pooled}:5432/portfolio?sslmode=require", url
admin["sslmode"] = "disable"  # a hosted database is never reached without TLS
assert d.address("x", "y", host, admin).endswith("sslmode=require")
assert d.names("ask-boris") == ("ask_boris", "ask_boris_writer", "ask_boris_serving")
PY

# --- wrong use -----------------------------------------------------------
if setup "Bad Name" 2>/dev/null; then bad "a wrong project name was accepted"; else
	ok "a wrong project name is refused"
fi
if DATABASE_ADMIN_URL="postgresql://hosted_admin:wrong-password@127.0.0.1:$port/portfolio" \
	LOCAL_SECRETS_FILE="$secrets" sh "$here/database-setup.sh" test demo-three >"$tmp/out" 2>&1; then
	bad "a wrong administrator password was accepted"
elif grep -q "wrong-password" "$tmp/out"; then
	bad "R-059 the administrator's password was printed in an error"
else
	ok "R-059 a refused administrator is reported without the password"
fi

if [ "$failures" -gt 0 ]; then
	echo "database-setup_test.sh: $failures failed" >&2
	exit 1
fi
echo "database-setup_test.sh: all passed"
