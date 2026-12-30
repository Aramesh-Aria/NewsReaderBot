# 01: PostgreSQL test harness and fresh-database migration verification

**What to build:** A runnable automated test setup for the project on Python 3.12 that runs against a real PostgreSQL test database and proves the existing Alembic migrations build the expected schema from an empty database. Test files must be committable (repository ignore rules currently exclude them), and tests must not silently fall back to SQLite.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] pytest and required test dependencies are declared, install and run on Python 3.12, and the repository ignore rules no longer exclude test files.
- [ ] The test suite can be pointed at a real PostgreSQL test database through a documented environment variable; when it is unset or unreachable, tests fail with a clear message instead of using SQLite.
- [ ] A migration verification test applies all Alembic migrations to an empty PostgreSQL database and asserts the resulting schema matches the models: `users`, `user_sources`, and `user_topics` exist with expected columns, the unique constraints on `users.chat_id`, `(user_sources.user_id, user_sources.source_domain)`, and `(user_topics.user_id, user_topics.topic_name)`, the enabled-lookup indexes on `user_sources`/`user_topics`, and no `user_queries` table remains.
- [ ] Tests are repeatable from a clean database and can be run with a single documented command.
