# NewsReaderBot — Project Context

## Overview
A bilingual (English/Farsi) Telegram bot that sends personalized news. Users pick **topics** and **sources** via inline keyboards; the bot queries [NewsAPI.org](https://newsapi.org/) and sends paginated results, translating headlines/descriptions to Farsi via an unofficial Google Translate endpoint. Currently runs as a long-running polling process (`python main.py`), intended to migrate to serverless (see `docs/adr/`).

## Stack
- Python 3.8+ (current codebase), `python-telegram-bot[job-queue]==20.6`, `httpx==0.25.1`, `requests==2.26.0`
- SQLAlchemy 1.4 + Alembic 1.11 (SQLite locally / PostgreSQL in prod), `psycopg2-binary`
- Config: `.env` loaded with `python-dotenv`

## Environment variables
| Var | Purpose |
|-----|---------|
| `BOT_TOKEN` | Telegram bot token (BotFather) — required |
| `API_KEY` | NewsAPI key — required |
| `DATABASE_URL` | SQLAlchemy URL (e.g. `postgresql://...`) — required |
| `RUN_MIGRATIONS` | `1` = run `alembic upgrade head` at startup |
| `DB_CREATE_TABLES` | `1` = `create_all()` for local/dev only |
| `SQLALCHEMY_ECHO` | `1` = SQL echo |
| `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT` | Postgres pool tuning (defaults 5/10/30) |
| `TRANSLATE_CONCURRENCY` | Translation concurrency (default 8) |
| `TRANSLATE_TIMEOUT_SECONDS` | Translation HTTP timeout (default 4) |
| `PERF_LOG` | `1` = debug perf timings |

## Code map
```
main.py                     entrypoint; logging to bot.log + stdout; run_polling
NewsBot/
  telegram_bot.py           TelegramBot class: handlers, menus, pagination, translation
  models.py                 SQLAlchemy models: User, UserSource, UserTopic
  db.py                     engine/sessionmaker, session_scope(), init_db()
  db_helper.py              user/topic/source query helpers
  news_fetcher.py           NewsFetcher: sync requests → NewsAPI
  categories.py             TOPIC_CATEGORIES, SOURCE_CATEGORIES + helpers
  setup.py                  commented-out legacy setup (ignore)
alembic/                    migrations (3 revisions); env.py honors DATABASE_URL
docs/adr/                   architecture decision records (planned serverless migration)
GLOSSARY.md                 canonical domain vocabulary
```
Note: `src/GEMINI.md` and `src/RUNFLARE.md` are old docs (also gitignored) that point at a non-existent `src/` source layout — trust `NewsBot/` and root files instead.

## Data model
- `users`: `chat_id` (unique string), name fields, `created_at`, `last_activity`, `language` (`en`/`fa`).
- `user_sources`: unique `(user_id, source_domain)`, `is_enabled`.
- `user_topics`: unique `(user_id, topic_name)`, `category`, `is_enabled`.

## Runtime flow
1. `main.py` → `TelegramBot(token, api_key)` → registers handlers → `app.run_polling(...)`.
2. Handlers call `db_helper` functions for persistence and `NewsFetcher.fetch_news_by_topics_and_sources` for news.
3. `JobQueue` schedules `send_scheduled_news` at fixed IRST hours; iterates all users.
4. News responses are paginated via inline buttons backed by `_news_pagination_cache` (in-memory, 1h TTL).

## Planned target state (from docs/adr, not implemented yet)
- **Runtime:** Vercel Function on the free Hobby plan (no credit card) serving a FastAPI ASGI app (`app` entrypoint, Python 3.12) with `/webhook` + `/send-scheduled-news`; Vercel env vars (Secret type, encrypted at rest) replace Secret Manager; per-instance asyncio lock because Fluid compute can share an instance across concurrent invocations; automated `setWebhook` registration.
- **DB:** Supabase PostgreSQL Free (no credit card; fresh; old VPS Postgres unavailable); runtime via shared pooler transaction mode (port 6543, `sslmode=require`, pool_size=1); migrations out-of-band with a separate connection.
- **Scheduling:** GitHub Actions daily cron at 08:00 Tehran (04:30 UTC), ~30 runs/month, manual dispatch; `X-Cron-Secret` auth; welcome message copy updated to once-daily 08:00 Tehran.
- **Caches:** remove `_news_pagination_cache` and `_translation_cache`; pagination expiry message prompts `/news` again; no JobQueue.
- **Costs/caveats (all no credit card):** Vercel Hobby free (1M invocations, 4 Active CPU-hrs, 360 GB-hrs Provisioned Memory/month, 300s max function duration, 2GB max memory, 500MB Python bundle; exceeding limits can pause the project until quota resets); GitHub included compute `$12`/month (~2,000 Linux 2-core min; usage blocked rather than billed without a payment method); Supabase Free (pauses after 7 days inactivity, no automatic backups/PITR). Google Cloud was rejected because it requires a billing account and credit card even on free tier.
- **Verified facts & citations:** `docs/research/vercel-free-tier-facts.md` and `docs/research/serverless-deployment-facts.md`.
