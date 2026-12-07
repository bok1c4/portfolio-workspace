"""Fixtures shared by more than one test module."""

import postgres_database
import pytest


@pytest.fixture(scope="session")
def database() -> postgres_database.Database:
    """The throwaway Postgres of contract C-011, rule C011-21, set up once."""
    return postgres_database.start()
