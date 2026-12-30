# 07: Vercel Hobby deployment readiness on Python 3.12 with Supabase pooler settings

**What to build:** Make the FastAPI service deployable as a Vercel Function on the free Hobby plan without a credit card, on Python 3.12, with dependencies compatible with that runtime. Required configuration comes from Vercel environment variables (sensitive values stored as Secret variables), startup automatically running migrations or creating tables is removed from the deployed path, and PostgreSQL connections use a module-scoped engine sized for Supabase's shared pooler in transaction mode.

**Blocked by:** 05, 06

**Status:** ready-for-agent

- [ ] The project matches Vercel's FastAPI detection (top-level FastAPI `app` in a supported entrypoint, dependencies in `requirements.txt`, Python 3.12 pinned), builds and runs on Python 3.12 with compatible dependencies, drops the unused job-queue extra, and requires no paid plan, credit card, container, or Google Cloud resources.
- [ ] Required environment variables (`BOT_TOKEN`, `API_KEY`, `DATABASE_URL`, `TELEGRAM_WEBHOOK_SECRET`, `SCHEDULED_NEWS_SECRET`) are validated at startup with a clear failure when missing; sensitive values are never logged; optional existing tuning variables still work; secrets are configured as Vercel environment variables of type Secret rather than Secret Manager.
- [ ] The deployed entrypoint does not run Alembic migrations or create tables automatically; migrations are documented and runnable out-of-band through a separate migration connection.
- [ ] The PostgreSQL SQLAlchemy engine is created once at module scope and uses pool size 1, no overflow, and pre-ping, compatible with Supabase's transaction pooler on port 6543 with SSL required and no reliance on server-side prepared statements.
- [ ] Any Vercel configuration keeps function duration within Hobby limits (300 seconds maximum); the service runs locally on Python 3.12 against PostgreSQL and the full test suite passes.
