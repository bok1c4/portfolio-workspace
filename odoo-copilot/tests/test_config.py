"""Configuration: which Odoo the backend talks to (R-042), and that it names
no model (R-113)."""

from collections.abc import Iterator, Mapping

import pytest

from odoo_copilot import config

KEY_OC = "test-key-oc-not-a-real-key"
KEY_DI = "test-key-di-not-a-real-key"


def _environ(**overrides: str | None) -> dict[str, str]:
    env = {
        "ODOO_URL": "http://odoo.example.test:8069",
        "ODOO_DATABASE_OC": "oc_demo",
        "ODOO_API_KEY_OC": KEY_OC,
    }
    for name, value in overrides.items():
        if value is None:
            env.pop(name, None)
        else:
            env[name] = value
    return env


def test_r042_address_database_and_key_come_from_configuration():
    settings = config.load(_environ())
    assert settings.odoo.url == "http://odoo.example.test:8069"
    assert settings.odoo.database == "oc_demo"
    assert settings.odoo.api_key == KEY_OC
    assert settings.intake is None


def test_r042_any_odoo_any_database_name():
    # A company's own Odoo (G-5): another address, another database name.
    settings = config.load(
        _environ(ODOO_URL="https://erp.company.example/", ODOO_DATABASE_OC="company-prod.2026")
    )
    # A trailing slash is dropped, so paths join cleanly.
    assert settings.odoo.url == "https://erp.company.example"
    assert settings.odoo.database == "company-prod.2026"


def test_r042_the_intake_database_is_configured_with_its_own_key():
    settings = config.load(_environ(ODOO_DATABASE_DI="di_demo", ODOO_API_KEY_DI=KEY_DI))
    assert settings.intake is not None
    assert settings.intake.url == settings.odoo.url
    assert settings.intake.database == "di_demo"
    assert settings.intake.api_key == KEY_DI


@pytest.mark.parametrize("missing", ["ODOO_URL", "ODOO_DATABASE_OC", "ODOO_API_KEY_OC"])
def test_r042_a_missing_setting_is_named(missing):
    with pytest.raises(config.ConfigError, match=missing):
        config.load(_environ(**{missing: None}))


@pytest.mark.parametrize("blank", ["ODOO_URL", "ODOO_DATABASE_OC", "ODOO_API_KEY_OC"])
def test_r042_a_blank_setting_counts_as_missing(blank):
    with pytest.raises(config.ConfigError, match=blank):
        config.load(_environ(**{blank: "  "}))


@pytest.mark.parametrize(
    "pair",
    [{"ODOO_DATABASE_DI": "di_demo"}, {"ODOO_API_KEY_DI": KEY_DI}],
)
def test_r042_the_intake_database_needs_both_its_settings(pair):
    with pytest.raises(config.ConfigError, match="ODOO_DATABASE_DI and ODOO_API_KEY_DI"):
        config.load(_environ(**pair))


@pytest.mark.parametrize(
    "url",
    [
        "odoo.example.test:8069",  # no scheme
        "ftp://odoo.example.test",
        "http://user:secret@odoo.example.test",  # credentials belong in the key
        "http://odoo.example.test/odoo",  # JSON-2 lives at the root
        "http://odoo.example.test?db=x",
        "http://",
    ],
)
def test_r042_the_address_is_an_http_origin(url):
    with pytest.raises(config.ConfigError, match="ODOO_URL"):
        config.load(_environ(ODOO_URL=url))


@pytest.mark.parametrize("name", ["oc demo", "oc;drop", "", "x" * 64, "-oc"])
def test_r042_a_database_name_is_checked(name):
    with pytest.raises(config.ConfigError, match="ODOO_DATABASE_OC"):
        config.load(_environ(ODOO_DATABASE_OC=name))


def test_r115_keys_and_odoos_address_stay_out_of_reprs_and_errors():
    settings = config.load(_environ(ODOO_DATABASE_DI="di_demo", ODOO_API_KEY_DI=KEY_DI))
    for text in (repr(settings), str(settings), repr(settings.odoo), repr(settings.intake)):
        assert KEY_OC not in text
        assert KEY_DI not in text
        assert "odoo.example.test" not in text
    with pytest.raises(config.ConfigError) as caught:
        config.load(_environ(ODOO_URL="http://bad url", ODOO_API_KEY_OC=KEY_OC))
    assert KEY_OC not in str(caught.value)


class _Recording(Mapping[str, str]):
    """An environment that records every name the code looks up."""

    def __init__(self, values: dict[str, str]) -> None:
        self._values = values
        self.looked_up: list[str] = []

    def __getitem__(self, name: str) -> str:
        self.looked_up.append(name)
        return self._values[name]

    def __iter__(self) -> Iterator[str]:
        raise AssertionError("configuration must look names up, not list the environment")

    def __len__(self) -> int:
        return len(self._values)


def test_r113_configuration_reads_no_model_setting():
    env = _Recording(_environ(LLM_MODEL="some-model", ODOO_MODEL="x"))
    config.load(env)
    assert env.looked_up, "load() must read the environment it is given"
    assert not [name for name in env.looked_up if "MODEL" in name.upper()]
