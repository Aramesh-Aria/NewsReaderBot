# 07: Render Free deployment readiness on Python 3.12 with Supabase pooler settings

**What to build:** Make the FastAPI service deployable as a Render Free Web Service without a credit card, on Python 3.12, with dependencies compatible with that runtime. Required configuration comes from Render environment variables, startup automatically running migrations or creating tables is removed from the deployed path, and PostgreSQL connections use a module-scoped engine sized for Supabase's shared pooler in transaction mode.

**Blocked by:** 05, 06

**Status:** done

- [x] The project runs as a Render Web Service from `main:app` with dependencies in `requirements.txt`, Python 3.12 pinned, a `$PORT`-aware Uvicorn start command in `render.yaml`, and no paid plan, credit card, container, or Google Cloud resources.
- [x] Required environment variables (`BOT_TOKEN`, `API_KEY`, `DATABASE_URL`, `TELEGRAM_WEBHOOK_SECRET`, `SCHEDULED_NEWS_SECRET`) are validated at startup with a clear failure when missing; sensitive values are never logged; optional existing tuning variables still work; secrets are configured in Render's environment settings.
- [x] The deployed entrypoint does not run Alembic migrations or create tables automatically; migrations are documented and runnable out-of-band through a separate migration connection.
- [x] The PostgreSQL SQLAlchemy engine is created once at module scope and uses pool size 1, no overflow, and pre-ping, compatible with Supabase's transaction pooler on port 6543 with SSL required and no reliance on server-side prepared statements.
- [x] `render.yaml` configures a free web service, a liveness health check, and a `$PORT`-aware Uvicorn command; the service runs locally on Python 3.12 against PostgreSQL and the full test suite passes.

## Comments

- Added explicit Python 3.12 configuration and a Render Free `$PORT`-aware service definition.
- Added startup validation for all runtime secrets without logging their values.
- Removed runtime table initialization and added `MIGRATION_DATABASE_URL` support for out-of-band Alembic migrations.
- Set PostgreSQL pool defaults to one connection, zero overflow, and pre-ping; bare PostgreSQL URLs are upgraded to `sslmode=require`.
- Replaced the blocked Vercel target with Render Free, added `render.yaml`, and added `GET /health` for Render health checks. Render's sleep/cold-start and ephemeral-filesystem limits are documented; Supabase remains the production database.
