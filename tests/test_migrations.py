"""Fresh-database migration verification against a real PostgreSQL database."""

from __future__ import annotations

from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.dialects import postgresql

from NewsBot.models import Base

MODEL_TABLES = ("users", "user_sources", "user_topics")


def _migrated_column_signature(column: dict) -> tuple[str, str, bool]:
    return (
        column["name"],
        column["type"].compile(dialect=postgresql.dialect()),
        column["nullable"],
    )


def _model_column_signature(column) -> tuple[str, str, bool]:
    return (
        column.name,
        column.type.compile(dialect=postgresql.dialect()),
        column.nullable,
    )


def test_alembic_migrations_build_expected_schema_from_empty_database(
    empty_postgres_database,
    alembic_config,
) -> None:
    command.upgrade(alembic_config, "head")

    inspector = inspect(empty_postgres_database)
    tables = set(inspector.get_table_names())
    assert tables == {*MODEL_TABLES, "alembic_version"}
    assert "user_queries" not in tables

    with empty_postgres_database.connect() as connection:
        versions = connection.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
    assert versions == ["c4c2b6a2d1f3"]

    for table_name in MODEL_TABLES:
        model_columns = {
            _model_column_signature(column)
            for column in Base.metadata.tables[table_name].columns
        }
        migrated_columns = {
            _migrated_column_signature(column)
            for column in inspector.get_columns(table_name)
        }
        assert migrated_columns == model_columns

        primary_key = inspector.get_pk_constraint(table_name)
        assert primary_key["constrained_columns"] == ["id"]

        foreign_keys = inspector.get_foreign_keys(table_name)
        if table_name in ("user_sources", "user_topics"):
            assert any(
                foreign_key["constrained_columns"] == ["user_id"]
                and foreign_key["referred_table"] == "users"
                and foreign_key["referred_columns"] == ["id"]
                for foreign_key in foreign_keys
            )
        else:
            assert foreign_keys == []

    unique_columns = {
        table_name: {
            tuple(constraint["column_names"])
            for constraint in inspector.get_unique_constraints(table_name)
        }
        for table_name in MODEL_TABLES
    }
    assert ("chat_id",) in unique_columns["users"]
    assert ("user_id", "source_domain") in unique_columns["user_sources"]
    assert ("user_id", "topic_name") in unique_columns["user_topics"]

    source_unique_names = {
        constraint["name"]: tuple(constraint["column_names"])
        for constraint in inspector.get_unique_constraints("user_sources")
    }
    assert source_unique_names == {"uq_user_source": ("user_id", "source_domain")}

    topic_unique_names = {
        constraint["name"]: tuple(constraint["column_names"])
        for constraint in inspector.get_unique_constraints("user_topics")
    }
    assert topic_unique_names == {"uq_user_topic": ("user_id", "topic_name")}

    source_indexes = {
        index["name"]: index["column_names"]
        for index in inspector.get_indexes("user_sources")
    }
    assert source_indexes.get("ix_user_sources_user_id_is_enabled") == [
        "user_id",
        "is_enabled",
    ]

    topic_indexes = {
        index["name"]: index["column_names"]
        for index in inspector.get_indexes("user_topics")
    }
    assert topic_indexes.get("ix_user_topics_user_id_is_enabled") == [
        "user_id",
        "is_enabled",
    ]
