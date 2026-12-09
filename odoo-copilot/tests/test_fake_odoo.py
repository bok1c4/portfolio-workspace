"""The fake JSON-2 server (tests/fake_odoo.py; design, "Test strategy").

Every unit test of a module that talks to Odoo runs against this fake, so
it must answer as Odoo 20.0's JSON-2 API does. What it copies from Odoo's
source, and what it assumes until task T-02's integration test checks it
against a real Odoo 20.0, is listed in fake_odoo.py's docstring.

R-042: given a second Odoo with its own data, a client configured for it
reads that Odoo's data. These tests prove the fake can stand in for two
Odoos at once; the read tools' own R-042 test arrives with task T-05.
"""

import json
import urllib.error
import urllib.request

import fake_odoo
import pytest

from odoo_copilot import config

KEY = "test-key-not-a-real-key"
OTHER_KEY = "test-key-other-not-a-real-key"


def _call(
    url,
    model,
    method,
    body=None,
    *,
    key=KEY,
    database="oc_demo",
    http_method="POST",
    content_type="application/json",
):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(
        f"{url}/json/2/{model}/{method}", data=data, method=http_method
    )
    if key is not None:
        request.add_header("Authorization", f"bearer {key}")
    if database is not None:
        request.add_header("X-Odoo-Database", database)
    if content_type is not None:
        request.add_header("Content-Type", content_type)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


@pytest.fixture
def odoo():
    database = fake_odoo.sample_database(keys={KEY: fake_odoo.READER})
    with fake_odoo.FakeOdoo({"oc_demo": database}) as server:
        yield server


def test_r042_search_read_answers_with_the_records_as_the_whole_body(odoo):
    status, body = _call(
        odoo.url,
        "res.partner",
        "search_read",
        {"domain": [["is_company", "=", True]], "fields": ["name"], "order": "id"},
    )
    assert status == 200
    assert isinstance(body, list)
    assert body and all(set(row) == {"id", "name"} for row in body)
    assert [row["name"] for row in body] == [
        p["name"] for p in fake_odoo.sample_partners() if p["is_company"]
    ]


def test_r042_domains_combine_with_and_or_not(odoo):
    domain = ["|", ["name", "ilike", "roast"], "!", ["is_company", "=", True]]
    status, body = _call(
        odoo.url, "res.partner", "search_read", {"domain": domain, "fields": ["name", "is_company"]}
    )
    assert status == 200
    for row in body:
        assert "roast" in row["name"].lower() or not row["is_company"]
    assert body


def test_r042_limit_offset_and_count(odoo):
    _, everything = _call(odoo.url, "res.partner", "search_read", {"domain": [], "fields": ["id"]})
    _, page = _call(
        odoo.url,
        "res.partner",
        "search_read",
        {"domain": [], "fields": ["id"], "offset": 1, "limit": 2},
    )
    assert page == everything[1:3]
    status, count = _call(odoo.url, "res.partner", "search_count", {"domain": []})
    assert (status, count) == (200, len(everything))


def test_r042_read_takes_ids_and_fields_get_describes_fields(odoo):
    status, rows = _call(odoo.url, "res.partner", "read", {"ids": [1], "fields": ["name"]})
    assert status == 200 and rows == [{"id": 1, "name": fake_odoo.sample_partners()[0]["name"]}]
    status, fields = _call(
        odoo.url, "res.partner", "fields_get", {"attributes": ["string", "type"]}
    )
    assert status == 200
    assert fields["name"] == {"string": "Name", "type": "char"}


def test_r042_two_odoos_each_answer_from_their_own_data():
    first = fake_odoo.sample_database(keys={KEY: fake_odoo.READER})
    second = fake_odoo.sample_database(
        keys={OTHER_KEY: fake_odoo.READER},
        partners=[
            {"name": "Harbour Tea Importers", "is_company": True, "email": "t@harbour.example"}
        ],
    )
    with fake_odoo.FakeOdoo({"oc_demo": first}) as a, fake_odoo.FakeOdoo({"company": second}) as b:
        settings = config.load(
            {
                "ODOO_URL": b.url,
                "ODOO_DATABASE_OC": "company",
                "ODOO_API_KEY_OC": OTHER_KEY,
            }
        )
        status, body = _call(
            settings.odoo.url,
            "res.partner",
            "search_read",
            {"domain": [], "fields": ["name"]},
            key=settings.odoo.api_key,
            database=settings.odoo.database,
        )
        assert (status, body) == (200, [{"id": 1, "name": "Harbour Tea Importers"}])
        # The first Odoo neither knows the second's key nor its database.
        assert (
            _call(
                a.url,
                "res.partner",
                "search_count",
                {"domain": []},
                key=OTHER_KEY,
                database="oc_demo",
            )[0]
            == 401
        )
        assert (
            _call(a.url, "res.partner", "search_count", {"domain": []}, database="company")[0]
            == 404
        )


def test_r042_one_server_several_databases_chosen_by_header():
    oc = fake_odoo.sample_database(keys={KEY: fake_odoo.READER})
    di = fake_odoo.sample_database(keys={OTHER_KEY: fake_odoo.READER}, partners=[])
    with fake_odoo.FakeOdoo({"oc_demo": oc, "di_demo": di}) as odoo:
        assert _call(
            odoo.url,
            "res.partner",
            "search_count",
            {"domain": []},
            key=OTHER_KEY,
            database="di_demo",
        ) == (200, 0)
        # A key belongs to its database's user only.
        assert (
            _call(
                odoo.url,
                "res.partner",
                "search_count",
                {"domain": []},
                key=OTHER_KEY,
                database="oc_demo",
            )[0]
            == 401
        )


def _assert_error(status, body, expected_status, name_suffix):
    assert status == expected_status
    assert set(body) == {"name", "message", "arguments", "context", "debug"}
    assert body["name"].endswith(name_suffix)


@pytest.mark.parametrize("key", [None, "wrong-key"])
def test_r042_a_missing_or_wrong_key_is_401(odoo, key):
    status, body = _call(odoo.url, "res.partner", "search_count", {"domain": []}, key=key)
    _assert_error(status, body, 401, "Unauthorized")


def test_r042_an_unknown_model_is_404_with_odoos_message(odoo):
    status, body = _call(odoo.url, "no.such.model", "search_count", {"domain": []})
    _assert_error(status, body, 404, "NotFound")
    assert "the model 'no.such.model' does not exist" in body["message"]


@pytest.mark.parametrize("method", ["no_such_method", "_read", "_search"])
def test_r042_an_unknown_or_private_method_is_404(odoo, method):
    status, body = _call(odoo.url, "res.partner", method, {})
    _assert_error(status, body, 404, "NotFound")


def test_r042_unexpected_arguments_are_422(odoo):
    status, body = _call(odoo.url, "res.partner", "search_count", {"domain": [], "bogus": 1})
    _assert_error(status, body, 422, "UnprocessableEntity")


def test_r042_ids_on_a_model_method_are_422(odoo):
    status, body = _call(odoo.url, "res.partner", "search_read", {"ids": [1], "domain": []})
    _assert_error(status, body, 422, "UnprocessableEntity")
    assert "cannot call res.partner.search_read with ids" in body["message"]


@pytest.mark.parametrize("http_method", ["GET", "PUT", "DELETE"])
def test_r042_only_post_reaches_a_method(odoo, http_method):
    body = None if http_method == "GET" else {}
    status, error = _call(odoo.url, "res.partner", "search_count", body, http_method=http_method)
    _assert_error(status, error, 404, "NotFound")
    assert "Did you mean POST /json/2/<model>/<method>?" in error["message"]


def test_r114_a_model_the_user_may_not_read_is_403(odoo):
    status, body = _call(odoo.url, "res.users", "search_count", {"domain": []})
    _assert_error(status, body, 403, "AccessError")


def test_r042_reading_a_missing_record_is_an_error(odoo):
    status, body = _call(odoo.url, "res.partner", "read", {"ids": [9999], "fields": ["name"]})
    _assert_error(status, body, 404, "MissingError")


def test_r042_every_call_is_recorded_without_its_key(odoo):
    _call(odoo.url, "res.partner", "search_count", {"domain": []})
    _call(odoo.url, "res.partner", "search_count", {"domain": []}, key="wrong-key")
    assert [(c.database, c.model, c.method, c.status) for c in odoo.calls] == [
        ("oc_demo", "res.partner", "search_count", 200),
        ("oc_demo", "res.partner", "search_count", 401),
    ]
    assert KEY not in repr(odoo.calls) and "wrong-key" not in repr(odoo.calls)


def test_r042_the_fake_listens_on_the_loopback_address_only(odoo):
    assert odoo.url.startswith("http://127.0.0.1:")


def test_r042_the_sample_data_is_synthetic_and_repeatable():
    # Rule 6: invented names on reserved example domains only.
    partners = fake_odoo.sample_partners()
    assert partners == fake_odoo.sample_partners()
    for partner in partners:
        if partner.get("email"):
            assert partner["email"].endswith(".example")


def test_r042_an_empty_field_is_false_never_null(odoo):
    # Odoo sends `false` for an empty char field; a client written against
    # `null` would break on a real Odoo.
    status, rows = _call(odoo.url, "res.partner", "search_read", {"domain": [], "fields": []})
    assert status == 200
    assert all(value is not None for row in rows for value in row.values())
    assert any(row["email"] is False for row in rows)
