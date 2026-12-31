# NewsReaderBot

NewsReaderBot is a bilingual English/Farsi Telegram bot that fetches personalized
news from [NewsAPI.org](https://newsapi.org/). Users choose topics and sources,
and the bot keeps those preferences in PostgreSQL.

The production architecture is request-driven:

- Telegram sends updates to the FastAPI `POST /webhook` endpoint deployed as a
  Render Free Web Service.
- Supabase PostgreSQL stores users and preferences. Runtime traffic uses the
  shared transaction pooler; Alembic migrations run out of band.
- GitHub Actions calls `POST /send-scheduled-news` once per day at 08:00 Tehran
  time (04:30 UTC). The workflow also supports manual dispatch.
- Polling, `JobQueue`, and both in-memory caches are removed from the runtime.

This setup is designed for Render Free, Supabase Free, and GitHub
Actions allowances and does not require a credit card or billing account.

## Live bot

The bot is live on Telegram: [@news_ariabot](https://t.me/news_ariabot)

## Features

- Personalized news by topic and source
- English and Farsi user interfaces
- Topic and source menus with inline buttons
- On-demand `/news` with pagination
- Daily personalized delivery at 08:00 Tehran time
- Persistent user preferences in PostgreSQL
- Webhook authentication and a separate scheduled-broadcast secret
- Live Telegram bot: [@news_ariabot](https://t.me/news_ariabot)

## Bot commands

| Command | Purpose |
| --- | --- |
| `/start` | Register and choose a language |
| `/help` | Show available commands |
| `/news` | Fetch personalized news |
| `/topics` | Manage news topics |
| `/sources` | Manage news sources |
| `/info` | Show current preferences |
| `/language` | Change the bot language |
| `/delete` | Delete the user's data |

## Local development

Use Python 3.12 and PostgreSQL. The application does not fall back to SQLite
for tests, and the deployed service does not create tables or run migrations at
startup.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env_example .env
```

Edit `.env` with the required values. Keep `.env` private; it is ignored by
Git. A local development database can be used for `DATABASE_URL`, or you can
use the Supabase runtime pooler URL described in the operator runbook.

Apply the schema with a separate migration connection:

```bash
MIGRATION_DATABASE_URL="postgresql://..." python -m alembic upgrade head
```

Run the FastAPI app locally:

```bash
uvicorn main:app --reload
```

The app requires `BOT_TOKEN`, `API_KEY`, `DATABASE_URL`,
`TELEGRAM_WEBHOOK_SECRET`, and `SCHEDULED_NEWS_SECRET` when it starts.

## Tests

Tests require Python 3.12 and a dedicated, throwaway PostgreSQL database. The
harness resets that database's `public` schema, so never use a development or
production database as `TEST_DATABASE_URL`.

```bash
createdb -h localhost -p 5432 -U postgres newsbot_test
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/newsbot_test python -m pytest
```

See [docs/testing.md](docs/testing.md) for the test coverage and database
details.

## Deployment and operations

The complete, reproducible procedure is in
[docs/operator-runbook.md](docs/operator-runbook.md). It covers:

1. Creating a Supabase Free project and applying migrations with a separate
   session/direct connection
2. Deploying the FastAPI app to Render Free with Python 3.12
3. Setting Render environment variables
4. Registering and verifying the Telegram webhook
5. Setting GitHub repository secrets for the daily workflow
6. Running the workflow manually when a scheduled run is delayed or fails

The short webhook registration command is:

```bash
BOT_TOKEN="..." \
TELEGRAM_WEBHOOK_SECRET="..." \
python scripts/register_webhook.py --service-url https://<service>.onrender.com
```

The command calls Telegram `setWebhook` with the secret token, the `message`
and `callback_query` update types, and `drop_pending_updates=true`; it then
checks `getWebhookInfo`.

## Free-tier operational limits

- Render Free Web Services sleep after 15 minutes without inbound traffic and
  take about a minute to wake. The first Telegram request after sleep may be
  delayed and the service can restart at any time. Render grants 750 free
  instance hours per workspace each month; one service fits within that budget.
- Supabase Free provides a small database, can pause after inactivity, and does
  not include automatic backups or point-in-time recovery. The daily workflow
  normally keeps the database active, but this is not a guaranteed threshold.
- GitHub Actions includes free compute for this small daily workflow. Scheduled
  runs can be delayed or dropped, and public repositories can have schedules
  disabled after 60 days without repository activity. Use `workflow_dispatch`
  for a manual retry.

## Project layout

- `main.py`: FastAPI Render entrypoint and HTTP endpoints
- `NewsBot/`: Telegram handlers, database helpers, models, and webhook tooling
- `scripts/register_webhook.py`: idempotent webhook registration and verification
- `alembic/`: database migrations
- `.github/workflows/daily-scheduled-news.yml`: daily broadcast and manual dispatch
- `render.yaml`: Render service definition and non-secret defaults
- `docs/operator-runbook.md`: deployment and operator procedures
