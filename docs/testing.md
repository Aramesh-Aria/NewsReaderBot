# Testing

Tests run on Python 3.12 against a **real PostgreSQL** database. They never use SQLite and never fall back to it: if the test database is not configured or cannot be reached, pytest fails with a clear message.

## Prerequisites

- Python 3.12
- A reachable PostgreSQL server
- A dedicated, throwaway PostgreSQL database for tests

The test harness resets the `public` schema of the test database before tests that require an empty database. **Do not point `TEST_DATABASE_URL` at a development or production database** — all of its tables in `public` will be dropped.

## Setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Create an empty test database (adjust host/user credentials to match your PostgreSQL instance):

```bash
createdb -h localhost -p 5432 -U postgres newsbot_test
```

## Run the suite

The suite reads the PostgreSQL connection string from the `TEST_DATABASE_URL` environment variable. Run all tests with one command:

```bash
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/newsbot_test python -m pytest
```

`TEST_DATABASE_URL` must use a PostgreSQL SQLAlchemy URL (`postgresql://...` or `postgresql+psycopg2://...`). It is deliberately separate from `DATABASE_URL`, which the application uses at runtime.

## What is covered

- `tests/test_migrations.py` resets the test database to an empty schema, runs `alembic upgrade head`, and verifies that:
  - `users`, `user_sources`, and `user_topics` exist with the columns, types, nullability, primary keys, and foreign keys declared by the models;
  - the unique constraints on `users.chat_id`, `(user_sources.user_id, user_sources.source_domain)`, and `(user_topics.user_id, user_topics.topic_name)` exist;
  - the `(user_id, is_enabled)` lookup indexes exist on `user_sources` and `user_topics`;
  - the dropped `user_queries` table does not exist;
  - the database is at the latest Alembic revision.
