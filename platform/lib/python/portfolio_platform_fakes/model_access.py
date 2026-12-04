"""Both fakes of a model call, started together and wired to
``portfolio_platform.models`` (C-009, "Conformance": the test helper that
starts both fakes with limits loaded and sets the library's variables).

Use in a test::

    from portfolio_platform_fakes.model_access import ModelAccessFakes

    with ModelAccessFakes() as fakes:
        answer = models.generate([{"role": "user", "content": "hello"}])
        fakes.gateway.workers_ai = Step(kind="quota")   # script the next call
        fakes.store                                      # the CountStoreFake

On entry it starts the fake count store Worker (``store_env``, ``dev`` by
default) with the limits of ``platform/store/examples/limits.json`` (and any
``limits`` given over them) and the fake gateway; sets the five variables of
C009-2 for ``environment``; points the library's token check at the fake
gateway; gives the library a synthetic id for the production gateway token (the
real one is not known); and makes the library forget its token check, as a new process
would. On exit it puts all of that back and stops both fakes.

Every token and secret here is an obviously fake string. The development
token's identifier is the key record's, which is not secret.
"""

from __future__ import annotations

import json
import os
from typing import Any

from portfolio_platform import models
from portfolio_platform_fakes.count_store import CountStoreFake, store_dir
from portfolio_platform_fakes.gateway import GatewayFake

DEV_GATEWAY_TOKEN = "fake-gateway-token-dev-0001"
PROD_GATEWAY_TOKEN = "fake-gateway-token-prod-0001"
STORE_SECRET = "fake-count-store-secret"
# The production gateway token's id has not been read, so the library holds
# none and a production call fails closed. While the fakes run, the library is
# given this synthetic one for production, so the production path can be tested.
FAKE_PROD_TOKEN_ID = "e" * 32

# Synthetic. The embedding model's name and rates stand in for what T-16 writes
# from `config/models.yaml` (the store's `model.embed` and the rates of the
# model the answer names); the base examples name `@cf/example/embed` instead.
EMBEDDING_MODEL = f"workers-ai/{models.EMBEDDING_MODEL}"
EMBEDDING_LIMITS = {
    "model.embed": EMBEDDING_MODEL,
    f"rate_in.{EMBEDDING_MODEL}": 10000,
    f"rate_out.{EMBEDDING_MODEL}": 10000,
}
# The library's allowed list for the tests of a named model (R-054): one model
# at each provider. The store holds a rate for the first (`limits.json`); an
# OpenRouter model costs one request.
ALLOWED_NAMES = frozenset({"workers-ai/@cf/example/named", "openrouter/example/judge"})

VARIABLES = (
    "PLATFORM_ENVIRONMENT",
    "PLATFORM_GATEWAY_URL",
    "CLOUDFLARE_GATEWAY_TOKEN",
    "PLATFORM_COUNT_STORE_URL",
    "COUNT_STORE_SECRET",
)


def base_limits() -> dict[str, Any]:
    return dict(json.loads((store_dir() / "examples" / "limits.json").read_text())["limits"])


class ModelAccessFakes:
    def __init__(
        self,
        environment: str = "development",
        *,
        store_env: str | None = None,
        limits: dict[str, Any] | None = None,
        gateway_token: str | None = None,
        **store_options: Any,
    ):
        self.environment = environment
        self.store = CountStoreFake(
            store_env or ("prod" if environment == "production" else "dev"),
            STORE_SECRET,
            **store_options,
        )
        self.gateway = GatewayFake(
            gateway_token
            or (PROD_GATEWAY_TOKEN if environment == "production" else DEV_GATEWAY_TOKEN),
            token_ids={
                DEV_GATEWAY_TOKEN: models.GATEWAY_TOKEN_IDENTIFIERS["development"],
                PROD_GATEWAY_TOKEN: FAKE_PROD_TOKEN_ID,
            },
        )
        self._limits = limits
        self._saved_env: dict[str, str | None] = {}
        self._saved_verify_url = models.TOKEN_VERIFY_URL
        self._saved_plain_http = False
        self._saved_allowed = models.ALLOWED_MODELS
        self._saved_identifiers = models.GATEWAY_TOKEN_IDENTIFIERS

    def set_limits(self, overrides: dict[str, Any] | None = None) -> None:
        """Writes the base limits with ``overrides`` over them (``None``
        removes a name) through the store's own ``limits`` call."""
        limits = base_limits()
        limits.update(EMBEDDING_LIMITS)
        for name, value in (overrides or {}).items():
            if value is None:
                limits.pop(name, None)
            else:
                limits[name] = value
        self.store.store.limits({"limits": limits}, {})

    def environ(self) -> dict[str, str]:
        return {
            "PLATFORM_ENVIRONMENT": self.environment,
            "PLATFORM_GATEWAY_URL": self.gateway.url,
            "CLOUDFLARE_GATEWAY_TOKEN": self.gateway.token,
            "PLATFORM_COUNT_STORE_URL": self.store.url,
            "COUNT_STORE_SECRET": STORE_SECRET,
        }

    def usage(self) -> dict[str, dict[str, int]]:
        """Today's usage in the fake store: provider -> reserved and used."""
        rows = self.store.store.usage({}, {"day": self.store.store.today()})["usage"]
        return {r["provider"]: {"reserved": r["reserved"], "used": r["used"]} for r in rows}

    def start(self) -> ModelAccessFakes:
        self.store.start()
        self.gateway.start()
        self.set_limits(self._limits)
        for name, value in self.environ().items():
            self._saved_env[name] = os.environ.get(name)
            os.environ[name] = value
        models.TOKEN_VERIFY_URL = self.gateway.verify_url
        # The fakes serve plain http on localhost; a production configuration
        # may point at a loopback address over http while they run (T-13).
        self._saved_plain_http = models._PLAIN_HTTP_TO_LOOPBACK_FOR_FAKES
        models._PLAIN_HTTP_TO_LOOPBACK_FOR_FAKES = True
        self._saved_allowed = models.ALLOWED_MODELS
        models.ALLOWED_MODELS = ALLOWED_NAMES
        self._saved_identifiers = models.GATEWAY_TOKEN_IDENTIFIERS
        models.GATEWAY_TOKEN_IDENTIFIERS = {
            **self._saved_identifiers,
            "production": FAKE_PROD_TOKEN_ID,
        }
        models._reset_process_state()
        return self

    def stop(self) -> None:
        models._wait_for_give_backs()
        for name, value in self._saved_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        models.TOKEN_VERIFY_URL = self._saved_verify_url
        models._PLAIN_HTTP_TO_LOOPBACK_FOR_FAKES = self._saved_plain_http
        models.ALLOWED_MODELS = self._saved_allowed
        models.GATEWAY_TOKEN_IDENTIFIERS = self._saved_identifiers
        models._reset_process_state()
        self.gateway.stop()
        self.store.stop()

    def __enter__(self) -> ModelAccessFakes:
        return self.start()

    def __exit__(self, *exc: object) -> None:
        self.stop()
