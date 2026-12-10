"""The reset command's settings, guard and marker values, without Odoo
(R-066, R-115; C-008, C008-10; ADR-0005)."""

from datetime import UTC, datetime, timedelta

import pytest

from odoo_copilot import marker
from odoo_copilot.config import ConfigError
from odoo_copilot.odoo import OdooError
from odoo_copilot.seed import command, write

ENV = {
    "RESET_DB_HOST": "postgres.odoo.svc",
    "RESET_DB_USER": "reset_job",
    "RESET_DB_PASSWORD": "throwaway-password-not-real",
    "ODOO_DB_ROLE": "odoo",
    "ODOO_FILESTORE_DIR": "/var/lib/odoo/filestore",
    "ODOO_URL": "http://odoo.odoo.svc:8069",
    "ODOO_API_KEY_SEED": "throwaway-key-not-real",
}


def test_r115_settings_keep_the_password_and_key_out_of_repr():
    s = command.settings(ENV)
    assert s.db_port == 5432 and s.intake_file is None
    text = repr(s)
    assert "throwaway-password-not-real" not in text
    assert "throwaway-key-not-real" not in text
    assert "odoo.odoo.svc" not in text


@pytest.mark.parametrize("missing", sorted(ENV))
def test_r066_a_missing_setting_is_named(missing):
    env = {k: v for k, v in ENV.items() if k != missing}
    with pytest.raises(ConfigError, match=missing):
        command.settings(env)


def test_r066_the_entry_point_takes_only_c008s_three_forms():
    for argv in (
        ["reset"],
        ["reset", "--database", "oc_app"],
        ["reset", "--database", "oc_demo", "--all"],
        ["drop"],
    ):
        with pytest.raises(SystemExit):
            command.main(argv, environ=ENV)


def test_r066_a_missing_setting_exits_2_before_any_connection():
    assert command.main(["reset", "--all"], environ={}) == 2


NOW = datetime(2026, 12, 9, 3, 17, tzinfo=UTC)


def test_r066_the_marker_carries_the_reset_hour():
    value = marker.new_value(NOW)
    random_part, hour = value.split(".")
    assert len(random_part) == 32 and int(random_part, 16) >= 0
    assert hour == "2026120903"
    assert marker.new_value(NOW) != value  # 128 random bits each time


def test_r066_the_guard_skips_only_within_the_same_utc_hour():
    value = marker.new_value(NOW)
    assert marker.reset_this_hour(value, NOW + timedelta(minutes=42))
    assert not marker.reset_this_hour(value, NOW + timedelta(hours=1))
    assert not marker.reset_this_hour(value, NOW - timedelta(minutes=18))
    assert not marker.reset_this_hour("resetting", NOW)
    assert not marker.reset_this_hour(None, NOW)


@pytest.mark.parametrize(
    ("cents", "text"),
    [(0, "0.00"), (5, "0.05"), (2600, "26.00"), (18000, "180.00"), (-250, "-2.50")],
)
def test_r063_money_leaves_as_decimal_text(cents, text):
    assert write._money(cents) == text


class _Recorder:
    def __init__(self):
        self.calls = []

    def call(self, model, method, **kw):
        self.calls.append((model, method, kw))
        return True


def test_r063_equal_values_are_written_in_one_call():
    client = _Recorder()
    write._write_grouped(client, "sale.order", {1: {"x": 1}, 2: {"x": 1}, 3: {"x": 2}})
    assert sorted((kw["ids"], kw["vals"]) for _, _, kw in client.calls) == [
        ([1, 2], {"x": 1}),
        ([3], {"x": 2}),
    ]


def test_r092_a_refused_row_stops_the_seed_with_odoos_words():
    class Refusing:
        def call(self, model, method, **kw):
            return {"ids": False, "messages": [{"type": "error", "message": "bad VAT"}]}

    with pytest.raises(write.SeedError, match="bad VAT"):
        write._load(Refusing(), "res.partner", ["id"], [["x"]])


class _Flaky:
    def __init__(self, answers):
        self.answers = list(answers)
        self.calls = 0

    def call(self, model, method, **kw):
        self.calls += 1
        answer = self.answers.pop(0)
        if isinstance(answer, str):
            raise OdooError(answer)
        return answer


def test_r064_the_command_waits_until_odoo_serves_the_restored_database():
    client = _Flaky(["not_found", "not_found", 0])
    pauses = []
    command.wait_until_served(client, pause=pauses.append, clock=lambda: 0.0)
    assert client.calls == 3 and pauses == [2.0, 2.0]


def test_r064_the_wait_gives_up_after_its_limit():
    client = _Flaky(["odoo_unreachable"] * 10)
    times = iter([0.0, 50.0, 130.0])
    with pytest.raises(OdooError, match="odoo_unreachable"):
        command.wait_until_served(
            client, timeout=120, pause=lambda _: None, clock=lambda: next(times)
        )


def test_r114_the_wait_does_not_hide_a_refusal():
    with pytest.raises(OdooError, match="authentication_failed"):
        command.wait_until_served(_Flaky(["authentication_failed"]), pause=lambda _: None)


class _Dropped(Exception):
    pass


def _guarded(monkeypatch, client):
    """reset_one with this client, where any drop raises _Dropped."""

    def recreate(*args, **kwargs):
        raise _Dropped

    monkeypatch.setattr(command, "_client", lambda s, database: client)
    monkeypatch.setattr(command.reset, "recreate", recreate)
    return lambda: command.reset_one(
        None, command.settings(ENV), "oc_demo", now=lambda: NOW, say=lambda _: None
    )


@pytest.mark.parametrize(
    "code", ["authentication_failed", "access_denied", "odoo_unreachable", "timeout"]
)
def test_r066_a_marker_odoo_refuses_to_read_stops_before_the_drop(monkeypatch, code):
    # A wrong or expired seed key, or Odoo down, must not wipe a working demo.
    run = _guarded(monkeypatch, _Flaky([code]))
    with pytest.raises(command.GuardRefused, match=code) as refused:
        run()
    assert refused.value.database == "oc_demo"


@pytest.mark.parametrize("code", ["not_found", "invalid_response"])
def test_r066_a_database_with_no_usable_marker_is_reset(monkeypatch, code):
    # not_found: Odoo does not serve the database (yet); invalid_response: an
    # empty marker, a reset that failed half way.
    run = _guarded(monkeypatch, _Flaky([code]))
    with pytest.raises(_Dropped):
        run()


def test_r066_the_command_names_the_database_it_did_not_drop(monkeypatch, capsys):
    # With --all, oc_demo is reset first; a refusal on di_demo must not claim
    # that nothing at all was dropped.
    done = []

    def reset_one(conn, s, database, **kw):
        if database == "di_demo":
            raise command.GuardRefused("authentication_failed", database)
        done.append(database)
        return True

    class Conn:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(command.psycopg, "connect", lambda **kw: Conn())
    monkeypatch.setattr(command.reset, "lock", lambda conn: Conn())
    monkeypatch.setattr(command, "reset_one", reset_one)
    assert command.main(["reset", "--all"], environ=ENV) == 1
    err = capsys.readouterr().err
    assert done == ["oc_demo"]
    assert "di_demo: the marker could not be read (Odoo answered authentication_failed)" in err
    assert "di_demo was not dropped" in err and "nothing was dropped" not in err
    assert "throwaway-key-not-real" not in err


def test_r063_variants_come_from_the_loaded_templates_not_from_codes():
    # Odoo's sample products live in the same database; a code lookup could
    # pick one of theirs. The variants are read from the templates load made.
    from odoo_copilot.seed import plan

    products = plan.generate(NOW.date()).products[:2]

    class Odoo:
        def __init__(self):
            self.calls = []

        def call(self, model, method, **kw):
            self.calls.append((model, method))
            if method == "load":
                return {"ids": [40, 41], "messages": []}
            assert (model, method) == ("product.template", "read")
            assert kw["ids"] == [40, 41]
            return [
                {"id": 41, "product_variant_id": [91, "b"]},
                {"id": 40, "product_variant_id": [90, "a"]},
            ]

    client = Odoo()
    assert write._products(client, products) == {
        products[0].xml_id: 90,
        products[1].xml_id: 91,
    }
    assert ("product.product", "search_read") not in client.calls
