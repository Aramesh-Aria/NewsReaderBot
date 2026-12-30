"""Shared pytest fixtures for tests that require a real PostgreSQL database."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import SQLAlchemyError

REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_DATABASE_URL_ENV = "TEST_DATABASE_URL"


def _redacted_url(url: str) -> str:
    try:
        return make_url(url).render_as_string(hide_password=True)
    except Exception:
        return "<invalid database URL>"


def _validate_test_database_url() -> str:
    url = os.environ.get(TEST_DATABASE_URL_ENV)
    if not url or not url.strip():
        pytest.fail(
            f"{TEST_DATABASE_URL_ENV} is not set. Tests require a real PostgreSQL "
            f"database and never fall back to SQLite. Set {TEST_DATABASE_URL_ENV} to "
            "a throwaway PostgreSQL database, for example:\n"
            f"  {TEST_DATABASE_URL_ENV}=postgresql://postgres:postgres@localhost:5432/"
            "newsbot_test python -m pytest",
            pytrace=False,
        )

    url = url.strip()
    try:
        parsed = make_url(url)
    except Exception as exc:
        pytest.fail(
            f"{TEST_DATABASE_URL_ENV} is not a valid SQLAlchemy database URL: {exc}",
            pytrace=False,
        )

    if parsed.get_backend_name() != "postgresql":
        pytest.fail(
            f"{TEST_DATABASE_URL_ENV} must point to PostgreSQL, got dialect "
            f"'{parsed.get_backend_name()}' ({_redacted_url(url)}). Tests never fall "
            "back to SQLite.",
            pytrace=False,
        )

    return url


@pytest.fixture(scope="session")
def test_database_url() -> str:
    """Return the reachable PostgreSQL test database URL from TEST_DATABASE_URL."""
    url = _validate_test_database_url()
    engine = create_engine(url, pool_pre_ping=True)
    connection_error: Exception | None = None
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        connection_error = exc
    finally:
        engine.dispose()
    if connection_error is not None:
        pytest.fail(
            f"Could not connect to the PostgreSQL test database at {_redacted_url(url)}: "
            f"{connection_error.__class__.__name__}: {connection_error}",
            pytrace=False,
        )
    return url


@pytest.fixture(scope="session", autouse=True)
def _require_postgres_test_database(test_database_url: str) -> None:
    """Fail the test run when the required PostgreSQL test database is unavailable."""
    return None


@pytest.fixture
def empty_postgres_database(test_database_url: str) -> Engine:
    """Reset the test database's public schema to empty and yield an engine for it."""
    engine = create_engine(
        test_database_url,
        isolation_level="AUTOCOMMIT",
        pool_pre_ping=True,
    )
    reset_error: Exception | None = None
    try:
        with engine.connect() as connection:
            connection.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
            connection.execute(text("CREATE SCHEMA public"))
    except SQLAlchemyError as exc:
        reset_error = exc
        engine.dispose()
    if reset_error is not None:
        pytest.fail(
            f"Could not reset the PostgreSQL test database at "
            f"{_redacted_url(test_database_url)}: "
            f"{reset_error.__class__.__name__}: {reset_error}",
            pytrace=False,
        )

    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def alembic_config(test_database_url: str, monkeypatch: pytest.MonkeyPatch) -> Config:
    """Alembic config whose migrations target the PostgreSQL test database."""
    monkeypatch.setenv("DATABASE_URL", test_database_url)
    config = Config(str(REPO_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(REPO_ROOT / "alembic"))
    config.set_main_option("sqlalchemy.url", test_database_url.replace("%", "%%"))
    return config
