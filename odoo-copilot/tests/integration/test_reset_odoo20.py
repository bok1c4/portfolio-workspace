"""The reset command end to end on a throwaway Odoo 20.0 (task T-03; R-060
to R-064, R-066, R-092, R-093, R-114).

Opt in with ``ODOO_COPILOT_ODOO20=1 sh scripts/test.sh``. It needs Docker
and takes a few minutes. Until a task wires it into the gate (OQ-039), a
pass is one-time evidence, recorded in STATUS.md with the image digests.

The fixture builds what C-008 describes, in miniature:

- Postgres with Odoo's role, which owns the templates, and the reset role,
  with ``CREATEDB`` and ``pg_signal_backend`` and no membership in Odoo's
  role (C008-8);
- ``oc_demo_template`` with C-008's modules and Odoo's sample data, the seed
  user, the reset marker reading ``resetting``, and per-line tax rounding
  (C008-4, C008-5, C008-9); ``di_demo_template`` copied from it;
- Odoo 20.0 serving ``oc_demo`` and ``di_demo`` only.

The seed user's API key is made inside this throwaway Odoo, as the owner
chose for tests ("Throwaway keys in tests", OQ-039). The test process holds
it in memory only; it is never printed, logged or written to a file, and it
dies with the containers. Every password here is random and throwaway too.
"""

from __future__ import annotations

import os
import secrets
import subprocess
import time
import urllib.request
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import psycopg
import pytest
from psycopg import sql

from odoo_copilot import marker
from odoo_copilot.config import OdooConnection
from odoo_copilot.odoo import OdooClient, OdooError
from odoo_copilot.seed import command, plan, reset

ODOO_IMAGE = (
    "docker.io/library/odoo:20.0"
    "@sha256:e5237d11009d07400a451d4365ace39a6a3dec78d97a4d6ba10fa94ade893548"
)
POSTGRES_IMAGE = (
    # The image C-008 names for the cluster (platform OQ-090), so the tests
    # and the demo run on one Postgres: 16.16 with pgvector 0.8.7.
    "docker.io/pgvector/pgvector:0.8.7-pg16"
    "@sha256:484e838076e04939d27d3e176e91c86eea96236126023be8d3059761122e579f"
)
MODULES = "contacts,sale_management,purchase,stock,account,base_import"

pytestmark = pytest.mark.skipif(
    os.environ.get("ODOO_COPILOT_ODOO20") != "1",
    reason="set ODOO_COPILOT_ODOO20=1 to build a throwaway Odoo 20.0 with Docker",
)

# Run inside `odoo shell` on the template: the seed user (C-008's managers,
# and "Products / Create", which Odoo 20.0 needs to create products), its
# throwaway key, the marker, and per-line tax rounding. Prints only the key,
# on one line, for the test process to read from the pipe.
SETUP = """
groups = [env.ref(x).id for x in (
    "base.group_user", "sales_team.group_sale_manager", "purchase.group_purchase_manager",
    "stock.group_stock_manager", "account.group_account_manager",
    "product.group_product_manager")]
Users = env["res.users"]
field = "group_ids" if "group_ids" in Users._fields else "groups_id"
user = Users.create({"name": "Seed", "login": "seed", field: [(6, 0, groups)]})
env["res.partner"].load(["id", "name", "active", "ref"],
                        [["__odoo_copilot__.reset_marker", "Reset marker", "0", "resetting"]])
env.company.tax_calculation_rounding_method = "round_per_line"
key = env["res.users.apikeys"].with_user(user).sudo()._generate("rpc", "throwaway", None)
print("KEY=" + key)
# A least-rights reader (a plain internal user), as the backend's users are
# at most, for T-02's marker probe (R-114).
reader = Users.create({"name": "Reader", "login": "reader",
                       field: [(6, 0, [env.ref("base.group_user").id])]})
Keys = env["res.users.apikeys"]
# C-007's user (T-10): an internal user with Invoicing's "Billing" rights,
# the least C-007 needs to create a draft vendor bill (R-114).
billing = Users.create({"name": "Billing", "login": "billing",
                        field: [(6, 0, [env.ref("base.group_user").id,
                                        env.ref("account.group_account_invoice").id])]})
print("BILLING=" + Keys.with_user(billing).sudo()._generate("rpc", "throwaway", None))
print("READER=" + Keys.with_user(reader).sudo()._generate("rpc", "throwaway", None))
# An expired key of the same reader (OQ-038): made valid, then its expiry
# moved into the past.
import datetime
soon = datetime.datetime.now() + datetime.timedelta(days=1)
expired = Keys.with_user(reader).sudo()._generate("rpc", "throwaway-expired", soon)
env.cr.execute("UPDATE res_users_apikeys SET expiration_date = now() - interval '1 day' "
               "WHERE user_id = %s AND name = 'throwaway-expired'", [reader.id])
print("EXPIRED=" + expired)
# OQ-038: how long may the reader itself make a key live?
try:
    Keys.with_user(reader)._generate("rpc", "throwaway-cap",
                                     datetime.datetime.now() + datetime.timedelta(days=400))
    print("CAP=none")
except Exception as error:
    print("CAP=" + str(error).replace(chr(10), " ")[:200])
env.cr.commit()
"""


def _docker(*args: str, input: str | None = None, check: bool = True) -> str:
    done = subprocess.run(
        ["docker", *args], input=input, capture_output=True, text=True, check=False
    )
    if check and done.returncode != 0:
        # Docker's own error, never our input (which may hold the key script).
        raise RuntimeError(f"docker {args[0]} failed: {done.stderr[-1500:]}")
    return done.stdout


class Fixture:
    def __init__(self, root: Path) -> None:
        self.name = f"oc-t03-{os.getpid()}-{secrets.token_hex(3)}"
        self.root = root
        self.pg_password = secrets.token_hex(16)
        self.odoo_password = secrets.token_hex(16)
        self.reset_password = secrets.token_hex(16)
        self.key = ""

    # -- Postgres --
    def admin(self, database: str = "postgres") -> psycopg.Connection:
        return psycopg.connect(
            host="127.0.0.1",
            port=self.pg_port,
            user="postgres",
            password=self.pg_password,
            dbname=database,
            autocommit=True,
        )

    def wait_for_postgres(self) -> None:
        for _ in range(60):
            try:
                with self.admin():
                    return
            except psycopg.OperationalError:
                time.sleep(1)
        raise RuntimeError("Postgres did not start")

    def odoo_run(
        self,
        *args: str,
        name: str,
        detach: bool = False,
        ports: bool = False,
        input: str | None = None,
    ) -> str:
        options = [
            "run",
            "--name",
            f"{self.name}-{name}",
            "--network",
            self.name,
            "-v",
            f"{self.root}:/var/lib/odoo",
            "-e",
            "HOST=db",
            "-e",
            "USER=odoo",
            "-e",
            "PASSWORD",
        ]
        if detach:
            options.append("-d")
        else:
            options += ["--rm", "-i"]
        if ports:
            options += ["-p", "127.0.0.1::8069"]
        env = {**os.environ, "PASSWORD": self.odoo_password}
        done = subprocess.run(
            ["docker", *options, ODOO_IMAGE, *args],
            input=input,
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        if done.returncode != 0:
            raise RuntimeError(f"odoo {name} failed: {done.stderr[-1500:]}")
        return done.stdout

    def up(self) -> None:
        self.root.chmod(0o777)
        _docker("network", "create", self.name)
        subprocess.run(
            [
                "docker",
                "run",
                "-d",
                "--name",
                f"{self.name}-db",
                "--network",
                self.name,
                "--network-alias",
                "db",
                "-e",
                "POSTGRES_PASSWORD",
                "-p",
                "127.0.0.1::5432",
                POSTGRES_IMAGE,
            ],
            env={**os.environ, "POSTGRES_PASSWORD": self.pg_password},
            capture_output=True,
            check=True,
        )
        self.pg_port = int(_docker("port", f"{self.name}-db", "5432/tcp").split(":")[-1])
        self.wait_for_postgres()
        with self.admin() as admin:
            admin.execute(
                sql.SQL("CREATE ROLE odoo LOGIN PASSWORD {}").format(
                    sql.Literal(self.odoo_password)
                )
            )
            admin.execute(
                sql.SQL("CREATE ROLE reset_job LOGIN CREATEDB PASSWORD {}").format(
                    sql.Literal(self.reset_password)
                )
            )
            admin.execute("GRANT pg_signal_backend TO reset_job")
            admin.execute("CREATE DATABASE oc_demo_template OWNER odoo")
        self.odoo_run(
            "odoo",
            "-d",
            "oc_demo_template",
            "-i",
            MODULES,
            "--with-demo",
            "--stop-after-init",
            "--no-http",
            "--log-level=warn",
            name="init",
        )
        out = self.odoo_run(
            "odoo",
            "shell",
            "-d",
            "oc_demo_template",
            "--db_host",
            "db",
            "--db_user",
            "odoo",
            "--db_password",
            self.odoo_password,
            "--no-http",
            "--log-level=warn",
            name="setup",
            input=SETUP,
        )
        lines = out.splitlines()

        def take(prefix: str) -> str:
            return next((x[len(prefix) :] for x in lines if x.startswith(prefix)), "")

        self.key = take("KEY=")
        self.reader_key = take("READER=")
        self.billing_key = take("BILLING=")
        self.expired_key = take("EXPIRED=")
        self.cap = take("CAP=")
        assert self.key and self.reader_key and self.expired_key and self.billing_key, (
            "the setup made no keys"
        )
        with self.admin() as admin:
            admin.execute("CREATE DATABASE di_demo_template TEMPLATE oc_demo_template OWNER odoo")
            for template in ("oc_demo_template", "di_demo_template"):
                with self.admin(template) as t:
                    t.execute("ALTER SCHEMA public OWNER TO odoo")
                admin.execute(
                    sql.SQL("ALTER DATABASE {} IS_TEMPLATE true").format(sql.Identifier(template))
                )
        # The filestore is written by the container's user. Copy the template's
        # inside a container, and open the tree to the test process, which
        # plays the reset job: in the cluster both run as Odoo's user.
        _docker(
            "run",
            "--rm",
            "--user",
            "root",
            "-v",
            f"{self.root}:/x",
            "--entrypoint",
            "sh",
            ODOO_IMAGE,
            "-c",
            "mkdir -p /x/filestore && if [ -d /x/filestore/oc_demo_template ]; then "
            "cp -a /x/filestore/oc_demo_template /x/filestore/di_demo_template; fi && "
            "chmod -R a+rwX /x",
        )
        self.odoo_run(
            "odoo",
            "--db-filter",
            "^(oc_demo|di_demo)$",
            "--no-database-list",
            "--workers",
            "0",
            name="odoo",
            detach=True,
            ports=True,
        )
        self.odoo_port = int(_docker("port", f"{self.name}-odoo", "8069/tcp").split(":")[-1])
        for _ in range(90):
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{self.odoo_port}/web/health", timeout=2
                ):
                    return
            except OSError:
                time.sleep(1)
        raise RuntimeError("Odoo did not start")

    def down(self) -> None:
        for part in ("odoo", "db", "init", "setup"):
            _docker("rm", "-fv", f"{self.name}-{part}", check=False)
        _docker("network", "rm", self.name, check=False)
        # Files the container wrote belong to its user; remove them from inside.
        _docker(
            "run",
            "--rm",
            "--user",
            "root",
            "-v",
            f"{self.root}:/x",
            "--entrypoint",
            "sh",
            ODOO_IMAGE,
            "-c",
            "rm -rf /x/* /x/.[!.]*",
            check=False,
        )

    # -- the reset command's view --
    def environ(
        self, intake_file: Path | None = None, seed_key: str | None = None
    ) -> dict[str, str]:
        env = {
            "RESET_DB_HOST": "127.0.0.1",
            "RESET_DB_PORT": str(self.pg_port),
            "RESET_DB_USER": "reset_job",
            "RESET_DB_PASSWORD": self.reset_password,
            "ODOO_DB_ROLE": "odoo",
            "ODOO_FILESTORE_DIR": str(self.root / "filestore"),
            "ODOO_URL": f"http://127.0.0.1:{self.odoo_port}",
            "ODOO_API_KEY_SEED": seed_key or self.key,
        }
        if intake_file is not None:
            env["INTAKE_FILE"] = str(intake_file)
        return env

    def client(self, database: str, key: str | None = None) -> OdooClient:
        url = f"http://127.0.0.1:{self.odoo_port}"
        return OdooClient(OdooConnection(url, database, key or self.key))

    def reset(self, database: str, now: datetime, intake_file: Path | None = None) -> bool:
        s = command.settings(self.environ(intake_file))
        with (
            psycopg.connect(
                host="127.0.0.1",
                port=self.pg_port,
                user="reset_job",
                password=self.reset_password,
                dbname="postgres",
                autocommit=True,
            ) as conn,
            reset.lock(conn),
        ):
            return command.reset_one(conn, s, database, now=lambda: now, say=lambda _: None)


# Sequential example numbers in each country's form, with valid check digits;
# not any company's (rule 6).
INTAKE = """
vendors:
  - {key: quill_paper, name: Quillmark Paper Supplies, vat: NL123456782B01, country: NL}
  - {key: harbour_tea, name: Harbour Tea Importers, vat: BE0123456749, country: BE}
taxes:
  - {key: vat21, name: "21% purchase (seed)", rate: "21.00"}
currencies: ["EUR", "USD"]
"""

NOON = datetime(2026, 12, 9, 12, tzinfo=UTC)


@pytest.fixture(scope="module")
def odoo20(tmp_path_factory):
    fixture = Fixture(tmp_path_factory.mktemp("odoo20"))
    try:
        fixture.up()
        yield fixture
    finally:
        fixture.down()


@pytest.fixture(scope="module")
def intake_file(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("intake") / "odoo-seed.yaml"
    path.write_text(INTAKE, encoding="utf-8")
    return path


def _snapshot(client: OdooClient) -> dict:
    """What the seed wrote, by fields a repeat must reproduce exactly."""
    sales = client.call(
        "sale.order",
        "search_read",
        domain=[["partner_id.customer_rank", ">", 0], ["origin", "=", False]],
        fields=["id", "name", "date_order", "state", "amount_total", "invoice_ids"],
        order="id",
    )
    moves = client.call(
        "account.move",
        "search_read",
        domain=[["move_type", "=", "out_invoice"]],
        fields=["id", "invoice_date", "invoice_date_due", "payment_state", "amount_total"],
        order="id",
    )
    return {"sales": sales, "moves": moves}


def _overdue(client: OdooClient, day: date) -> dict[str, int]:
    """Each overdue invoice's order name and how many days it is overdue."""
    rows = client.call(
        "account.move",
        "search_read",
        domain=[
            ["move_type", "=", "out_invoice"],
            ["state", "=", "posted"],
            ["payment_state", "in", ["not_paid", "partial"]],
            ["invoice_date_due", "<", day.isoformat()],
        ],
        fields=["invoice_origin", "invoice_date_due"],
    )
    # Odoo's own sample data has invoices with no origin; only those made from
    # the seeded orders count.
    return {
        r["invoice_origin"]: (day - date.fromisoformat(r["invoice_date_due"])).days
        for r in rows
        if r["invoice_origin"]
    }


def test_r063_r064_a_reset_writes_a_year_of_business(odoo20):
    assert odoo20.reset("oc_demo", NOON) is True
    client = odoo20.client("oc_demo")
    business = plan.generate(NOON.date())
    xml = client.call(
        "sale.order",
        "search_read",
        domain=[["name", "!=", False]],
        fields=["id"],
        order="id",
    )
    ids = client.call("sale.order", "get_external_id", ids=[r["id"] for r in xml])
    seeded = [i for i, x in ids.items() if x.startswith("__odoo_copilot__.sale_")]
    assert len(seeded) == len(business.sale_orders)
    assert client.call(
        "purchase.order", "search_count", domain=[["state", "=", "purchase"]]
    ) >= len(business.purchase_orders)
    assert client.call("stock.picking", "search_count", domain=[["state", "=", "done"]]) > 0
    overdue = _overdue(client, NOON.date())
    assert len(overdue) == len(business.overdue())
    paid = client.call(
        "account.move",
        "search_count",
        domain=[["move_type", "=", "out_invoice"], ["payment_state", "in", ["paid", "in_payment"]]],
    )
    assert paid == sum(1 for i in business.invoices if i.paid_on)


def test_r064_the_marker_is_set_last_with_the_hour(odoo20):
    client = odoo20.client("oc_demo")
    rows = client.call(
        "res.partner",
        "search_read",
        domain=[["name", "=", "Reset marker"], ["active", "=", False]],
        fields=["ref"],
        order="id",
    )
    assert len(rows) == 1
    assert rows[0]["ref"].endswith(".2026120912")
    assert len(rows[0]["ref"].split(".")[0]) == 32


def test_r066_a_second_reset_in_the_same_hour_is_skipped(odoo20):
    before = marker.read(odoo20.client("oc_demo"))
    assert odoo20.reset("oc_demo", NOON + timedelta(minutes=30)) is False
    assert marker.read(odoo20.client("oc_demo")) == before


def test_r114_the_least_rights_user_reads_the_marker(odoo20):
    # T-02's probe, as amended for OQ-040: ir.model.data is closed to this
    # user, and the marker is still found by its external id.
    client = odoo20.client("oc_demo", odoo20.reader_key)
    with pytest.raises(OdooError, match="^access_denied$"):
        client.call("ir.model.data", "search_count", domain=[])
    marker_id = marker.find(client)
    assert marker_id is not None
    assert marker.read(client).endswith(".2026120912")
    assert client.call("res.partner", "search", domain=[["id", "=", marker_id]]) == []
    with pytest.raises(OdooError, match="^access_denied$"):
        client.call("ir.config_parameter", "search", domain=[], limit=1)


def test_r053_a_stale_known_id_is_searched_again(odoo20):
    # What Odoo 20.0 answers for an id that no longer exists, and that read
    # still finds the marker either way.
    client = odoo20.client("oc_demo", odoo20.reader_key)
    gone = 10**9
    try:
        answer = client.call("res.partner", "get_external_id", ids=[gone])
        print(f"get_external_id on a missing id answered {answer!r}")
    except OdooError as error:
        print(f"get_external_id on a missing id raised {error.code}")
    assert marker.read(client, known_id=gone).endswith(".2026120912")


def test_r066_a_refused_seed_key_stops_the_reset_before_the_drop(odoo20):
    before = marker.read(odoo20.client("oc_demo"))
    # The seed user's own key, past its expiry: Odoo refuses it.
    s = command.settings(odoo20.environ(seed_key=odoo20.expired_key))
    with (
        psycopg.connect(
            host="127.0.0.1",
            port=odoo20.pg_port,
            user="reset_job",
            password=odoo20.reset_password,
            dbname="postgres",
            autocommit=True,
        ) as conn,
        reset.lock(conn),
        pytest.raises(command.GuardRefused, match="^authentication_failed$"),
    ):
        command.reset_one(
            conn, s, "oc_demo", now=lambda: NOON + timedelta(hours=3), say=lambda _: None
        )
    # The database was not dropped: the same marker, the seeded orders still there.
    assert marker.read(odoo20.client("oc_demo")) == before
    assert odoo20.client("oc_demo").call("sale.order", "search_count", domain=[]) > 0


def test_r042_an_expired_key_is_refused_and_a_live_one_works(odoo20):
    # T-02's second probe (OQ-038): the same user, one key past its expiry.
    live = odoo20.client("oc_demo", odoo20.reader_key)
    assert isinstance(live.call("res.partner", "search", domain=[], limit=1), list)
    with pytest.raises(OdooError, match="^authentication_failed$"):
        odoo20.client("oc_demo", odoo20.expired_key).call(
            "res.partner", "search", domain=[], limit=1
        )
    # OQ-038's evidence: what the user's own attempt at a 400-day key met.
    print(f"OQ-038 cap for a plain user: {odoo20.cap}")
    assert odoo20.cap


def test_r060_r093_the_same_day_gives_the_same_records_and_ids(odoo20):
    first = _snapshot(odoo20.client("oc_demo"))
    assert odoo20.reset("oc_demo", NOON + timedelta(hours=1)) is True
    second = _snapshot(odoo20.client("oc_demo"))
    assert first["sales"] and first == second


def test_r061_the_same_invoices_are_overdue_by_the_same_days(odoo20):
    before = _overdue(odoo20.client("oc_demo"), NOON.date())
    later = NOON + timedelta(days=30)
    assert odoo20.reset("oc_demo", later) is True
    after = _overdue(odoo20.client("oc_demo"), later.date())
    assert before and before == after


def test_r092_r093_di_demo_holds_the_files_entries_with_fixed_ids(odoo20, intake_file):
    assert odoo20.reset("di_demo", NOON, intake_file) is True
    client = odoo20.client("di_demo")

    def lookups():
        vendors = client.call(
            "res.partner",
            "search_read",
            domain=[["vat", "in", ["NL123456782B01", "BE0123456749"]]],
            fields=["id", "name", "active"],
            order="id",
        )
        taxes = client.call(
            "account.tax",
            "search_read",
            domain=[["name", "=", "21% purchase (seed)"]],
            fields=["id", "amount", "type_tax_use", "active"],
        )
        currencies = client.call(
            "res.currency",
            "search_read",
            domain=[["name", "in", ["EUR", "USD"]]],
            fields=["id", "name", "active"],
            order="name",
        )
        return vendors, taxes, currencies

    vendors, taxes, currencies = lookups()
    assert [v["name"] for v in vendors] == ["Quillmark Paper Supplies", "Harbour Tea Importers"]
    assert all(v["active"] for v in vendors)
    assert taxes and taxes[0]["amount"] == 21.0 and taxes[0]["type_tax_use"] == "purchase"
    assert [c["name"] for c in currencies] == ["EUR", "USD"]
    assert odoo20.reset("di_demo", NOON + timedelta(hours=1), intake_file) is True
    assert lookups() == (vendors, taxes, currencies)


def test_r114_the_reset_role_owns_the_databases_and_odoo_its_tables(odoo20):
    with odoo20.admin("oc_demo") as admin:
        owner = admin.execute(
            "SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname = 'oc_demo'"
        ).fetchone()[0]
        tables = admin.execute(
            "SELECT DISTINCT tableowner FROM pg_tables WHERE schemaname = 'public'"
        ).fetchall()
    assert owner == "reset_job"
    assert tables == [("odoo",)]
