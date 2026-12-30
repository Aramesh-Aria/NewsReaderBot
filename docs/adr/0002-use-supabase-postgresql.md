# ADR-0002: Use Supabase PostgreSQL as the Database

## Status
Accepted (amended 2026-12-30 after primary-source research)

## Context
The bot currently uses SQLAlchemy with a default SQLite database (`DATABASE_URL=sqlite:///newsreader.db`). SQLite stores data on a local disk file, which does not persist across serverless invocations because the serverless runtime provides an ephemeral filesystem. A previous PostgreSQL instance on the VPS is no longer accessible, so the database will be recreated from scratch.

A relational database is required to store users, topics, sources, and their preferences (SQLAlchemy models: `User`, `UserSource`, `UserTopic`).

Research findings (see `docs/research/serverless-deployment-facts.md`):
- Supabase recommends the **shared pooler in transaction mode** for serverless clients: IPv4, port 6543, application pool size 1 per warm instance, prepared statements disabled, SSL `sslmode=require`.
- Direct connections are IPv6-only on the Free plan; Supabase assigns migrations/backup tools to direct connections.
- Supabase Free provides 500 MB database size and pauses projects after 7 days of low activity; it has **no automatic backups, no PITR, and no documented high availability**.
- Transaction pooling does not support prepared statements, query pipelining, session-level state (`SET`/`RESET`, advisory locks, `LISTEN`/`NOTIFY`), temporary tables, or `WITH HOLD` cursors across transactions.

## Decision
Use Supabase PostgreSQL (Free plan, no credit card required) as the managed cloud database. Recreate the schema from scratch with Alembic on the empty database. Runtime traffic connects via the Supabase shared pooler in transaction mode (port 6543, IPv4) with `sslmode=require`, a module-scope SQLAlchemy engine, pool size 1, and no overflow. Migrations run out-of-band (operator/CI) using a separate migration connection (session pooler on port 5432 IPv4, or direct when IPv6 is reachable), not on application startup.

## Consequences

### Positive
- Persistent, shared database accessible from all serverless invocations.
- Free tier includes 500 MB PostgreSQL, sufficient for user preferences and metadata.
- IPv4 shared pooler works from serverless platforms.
- Runtime connection pattern matches Supabase's serverless guidance (small pool, SSL).

### Negative
- No automatic backups, PITR, or documented high availability on Free; if backups are required, a paid plan or manual dump process is needed.
- Project pauses after 7 days of low activity (restorable up to 1 year); daily broadcast activity likely prevents pausing but no exact threshold is published.
- Transaction pooling constrains prepared statements and session-level state.
- External network dependency; database latency adds to request time.
- Direct connection is IPv6-only on Free; the migration path must use the session pooler or an IPv6-capable runner.

### Risks / Mitigations
- **Risk:** Exceeding free tier limits as user count grows.
  - **Mitigation:** Monitor database size; upgrade or archive old data if needed.
- **Risk:** Connection exhaustion in concurrent invocations.
  - **Mitigation:** Pool size 1 per instance plus per-instance serialization of request handling in the Vercel function (ADR-0001); verify psycopg2 prepared-statement behavior against the transaction pooler.
- **Risk:** Data loss due to no automated backups.
  - **Mitigation:** Accept for the Free tier or add a manual/paid backup process later.
