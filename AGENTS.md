# Agent Notes — NewsReaderBot

## What this is
Python 3.8+ bilingual (EN/FA) Telegram news bot. It fetches personalized news from NewsAPI.org per user topics/sources, stores users/preferences in SQLAlchemy + Alembic, and currently runs as a long-running **polling** process.

## Run & verify
- Local run: `uvicorn main:app --reload` (requires `BOT_TOKEN`, `API_KEY`, `DATABASE_URL`, `TELEGRAM_WEBHOOK_SECRET`, and `SCHEDULED_NEWS_SECRET` in `.env`; loads `.env` via python-dotenv). Production runs as a FastAPI Vercel Function on Python 3.12.
- DB migrations: `MIGRATION_DATABASE_URL=... python -m alembic upgrade head` (out-of-band against a separate Supabase migration/session connection). `alembic/env.py` honors `MIGRATION_DATABASE_URL` before `DATABASE_URL`.
- Production never runs migrations or creates tables at startup. `MIGRATION_DATABASE_URL` is used only by the out-of-band Alembic command.
- Tests (Python 3.12, real PostgreSQL only, no SQLite fallback): `pip install -r requirements-dev.txt`, then `TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/newsbot_test python -m pytest`. The harness resets the test database's `public` schema before tests, so `TEST_DATABASE_URL` must point at a dedicated throwaway database. See `docs/testing.md`. No lint/typecheck config; also verify by running the bot and exercising commands; UI strings are bilingual (`en`/`fa`).

## Real module layout (ignore `src/`)
Despite `src/GEMINI.md` / `src/RUNFLARE.md` referencing `src/`, the actual package is `NewsBot/` at repo root:
- `main.py` — Vercel/FastAPI entrypoint with `/webhook` and `/send-scheduled-news`; it does not migrate or create tables at startup.
- `NewsBot/telegram_bot.py` — all handlers, callbacks, pagination, translation, scheduled jobs.
- `NewsBot/models.py` — `User`, `UserSource`, `UserTopic` (SQLAlchemy declarative).
- `NewsBot/db.py` — cached engine/sessionmaker; SQLite uses `NullPool`; Postgres pools via `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`; `session_scope()` context manager commits/rolls back.
- `NewsBot/db_helper.py` — all DB access helpers; do DB work here, not inline in handlers.
- `NewsBot/news_fetcher.py` — synchronous `requests` client against `https://newsapi.org/v2/everything` (hardcoded `language="en"`).
- `NewsBot/categories.py` — static `TOPIC_CATEGORIES` / `SOURCE_CATEGORIES` and lookup helpers.
- `alembic/versions/` — 3 migrations. `NewsBot/setup.py` is fully commented out (dead).
- The operator procedure is in `docs/operator-runbook.md`; README commands must remain executable against the current repository.

## Gotchas
- The deployed runtime has no pagination or translation cache and no `JobQueue`. Pagination callbacks return the localized expiry prompt when state is unavailable; daily delivery is triggered by GitHub Actions.
- `python-telegram-bot` is pinned to `20.6`; the app uses `updater(None)` and `job_queue(None)` and processes webhook updates directly.
- Translation uses the unofficial endpoint `https://translate.googleapis.com/translate_a/single`; tune via `TRANSLATE_CONCURRENCY` (default 8) and `TRANSLATE_TIMEOUT_SECONDS` (default 4).
- `PERF_LOG=1` enables debug perf timing logs.
- User language is stored in `users.language` (`'en'`/`'fa'`, nullable until first `/start` choice); every user-facing message must branch on it.
- `BOT_TOKEN` is used both for the application and for raw Telegram API calls (`self.base_url`), plus `https://translate.google.com/translate?...` links for Farsi articles.
- `.env` and `.cloud/` are gitignored; never commit secrets.

## Planned architecture (agreed, not yet implemented)
See `docs/adr/` for the current target, `docs/research/vercel-free-tier-facts.md` + `docs/research/serverless-deployment-facts.md` for verified facts, and `GLOSSARY.md` for canonical terms. Hard constraint: **no credit card/billing account** (Google Cloud is rejected because it requires one even on the free tier):
- ADR-0001: move polling → Telegram webhook served by FastAPI as a Vercel Function on the free Hobby plan (Python 3.12, no credit card, public HTTPS `*.vercel.app` URL, 300s max duration); secret-token auth on `/webhook`; PTB without Updater/JobQueue; per-instance asyncio lock for Fluid compute concurrency; Vercel env vars (Secret type) for secrets; automated `setWebhook`.
- ADR-0002: replace SQLite with a fresh Supabase PostgreSQL Free database (no credit card); runtime via shared pooler transaction mode (port 6543, pool_size=1, sslmode=require); migrations out-of-band with a separate connection.
- ADR-0003: replace JobQueue with a GitHub Actions daily cron (08:00 Tehran / 04:30 UTC) calling `/send-scheduled-news` with `X-Cron-Secret`; welcome message updated to describe once-daily delivery.
- ADR-0004: remove both in-memory caches for serverless compatibility.
Treat these as design decisions to follow, not as current state. The spec lives at `.scratch/serverless-migration/spec.md`; tickets will live under `.scratch/serverless-migration/issues/`.

## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature-slug>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Five canonical triage roles using default label strings: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` plus `docs/adr/` at the repo root. See `docs/agents/domain.md`.
