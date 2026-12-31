# NewsReaderBot — Project Context

## Overview
A bilingual (English/Farsi) Telegram bot that sends personalized news. Users pick **topics** and **sources** via inline keyboards; the bot queries [NewsAPI.org](https://newsapi.org/) and sends paginated results, translating headlines/descriptions to Farsi via an unofficial Google Translate endpoint. It runs as a FastAPI webhook service on Render (see `docs/adr/` and `docs/operator-runbook.md`).

## Stack
- Python 3.12, `python-telegram-bot==20.6`, `httpx==0.25.2`, `requests==2.34.2`
- SQLAlchemy 1.4 + Alembic 1.11 (SQLite locally / PostgreSQL in prod), `psycopg2-binary`
- Config: `.env` loaded with `python-dotenv`

## Environment variables
| Var | Purpose |
|-----|---------|
| `BOT_TOKEN` | Telegram bot token (BotFather) — required |
| `API_KEY` | NewsAPI key — required |
| `DATABASE_URL` | SQLAlchemy URL (e.g. `postgresql://...`) — required |
| `TELEGRAM_WEBHOOK_SECRET` | Secret header value required by `POST /webhook` |
| `SCHEDULED_NEWS_SECRET` | Secret header value required by `POST /send-scheduled-news` |
| `MIGRATION_DATABASE_URL` | Separate session/direct PostgreSQL URL for out-of-band Alembic migrations |
| `TEST_DATABASE_URL` | Dedicated throwaway PostgreSQL URL used by pytest |
| `TRANSLATE_CONCURRENCY` | Translation concurrency (default 8) |
| `TRANSLATE_TIMEOUT_SECONDS` | Translation HTTP timeout (default 4) |
| `PERF_LOG` | `1` = debug perf timings |

## Code map
```
main.py                     FastAPI entrypoint with /webhook and /send-scheduled-news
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
1. Render starts `main.py` with Uvicorn and initializes `TelegramBot(token, api_key)` once per process.
2. `POST /webhook` validates Telegram's secret header, decodes the update, and awaits `Application.process_update`.
3. Handlers call `db_helper` functions for persistence and `NewsFetcher.fetch_news_by_topics_and_sources` for news.
4. `POST /send-scheduled-news` validates the cron secret and broadcasts once daily from GitHub Actions.
5. Pagination has no cross-invocation cache; callbacks carry a target page and re-fetch the current news feed.

## Current target state
- **Runtime:** Render Free Web Service (no credit card) serving a FastAPI ASGI app (`main:app`, Python 3.12) with `/health`, `/webhook`, and `/send-scheduled-news`; Render environment variables; per-process asyncio lock; automated `setWebhook` registration. The free service sleeps after 15 minutes idle and has a cold start. See `docs/operator-runbook.md`.
- **DB:** Supabase PostgreSQL Free (no credit card; fresh; old VPS Postgres unavailable); runtime via shared pooler transaction mode (port 6543, `sslmode=require`, pool_size=1); migrations out-of-band with a separate connection.
- **Scheduling:** GitHub Actions daily cron at 08:00 Tehran (04:30 UTC), ~30 runs/month, manual dispatch; `X-Cron-Secret` auth; welcome message copy updated to once-daily 08:00 Tehran.
- **Caches:** `_news_pagination_cache` and `_translation_cache` are removed; pagination callbacks re-fetch by stateless page number; no JobQueue is used.
- **Costs/caveats (all no credit card):** Render Free (750 instance hours/month per workspace, sleeps after 15 minutes idle, ephemeral filesystem, cold start); GitHub included compute (usage can be blocked rather than billed without a payment method); Supabase Free (pauses after inactivity, no automatic backups/PITR). Google Cloud was rejected because it requires a billing account and credit card even on free tier.
- **Verified facts & citations:** `docs/research/serverless-deployment-facts.md`; Render-specific deployment constraints are recorded in ADR-0005 and the operator runbook.
