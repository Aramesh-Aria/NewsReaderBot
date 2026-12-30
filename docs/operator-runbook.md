# Operator runbook

This runbook deploys NewsReaderBot as a Vercel Function backed by a fresh
Supabase PostgreSQL Free database. It assumes no credit card or billing account
is available.

## 1. Prepare local tools

Install Python 3.12, PostgreSQL client tools, Git, and the Vercel and GitHub
CLIs if you want to use the command-line deployment path. Clone the repository,
then create a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env_example .env
```

Fill `.env` locally with a Telegram bot token, NewsAPI key, database URLs, and
both secrets. `.env` is ignored and must never be committed.

## 2. Create the Supabase database

1. Create a new project at [supabase.com](https://supabase.com/) on the Free
   plan. This deployment starts with an empty database; it does not migrate old
   SQLite or VPS data.
2. In the project's database connection settings, copy the shared **transaction
   pooler** connection string for runtime traffic. Use IPv4, port `6543`, the
   `postgres.<project-ref>` user, and `sslmode=require`. Set it as
   `DATABASE_URL`.
3. Copy a separate **session pooler** connection string on port `5432`, or a
   direct connection if the machine running migrations has IPv6 access. Set it
   as `MIGRATION_DATABASE_URL`. Do not use the transaction pooler for Alembic
   migrations.
4. Apply migrations from the repository root:

   ```bash
   MIGRATION_DATABASE_URL="postgresql://..." python -m alembic upgrade head
   ```

   This creates `users`, `user_sources`, and `user_topics`. Migrations are
   intentionally out of band. Do not set `RUN_MIGRATIONS` or
   `DB_CREATE_TABLES` in production.

The Supabase Free plan can pause after inactivity and does not provide
automatic backups or point-in-time recovery. Keep those limitations in mind
before storing data you cannot recreate.

## 3. Deploy to Vercel Hobby

1. Create a Vercel account and a new project from this repository. Select the
   free **Hobby** plan. No card or billing account is needed for this target.
2. Keep the repository root as the project root. Vercel detects the top-level
   `app` in `main.py`; `requirements.txt` supplies the Python dependencies.
   `vercel.json` pins Python 3.12 and the 300-second maximum function duration.
3. Add these Vercel environment variables for the Production environment. Mark
   sensitive values as Vercel **Secret** variables when the dashboard offers
   the type selector:

   | Variable | Value/source |
   | --- | --- |
   | `BOT_TOKEN` | Telegram BotFather token |
   | `API_KEY` | NewsAPI key |
   | `DATABASE_URL` | Supabase transaction pooler URL, port 6543 |
   | `TELEGRAM_WEBHOOK_SECRET` | Random 32+ character token using only `A-Z`, `a-z`, `0-9`, `_`, `-` |
   | `SCHEDULED_NEWS_SECRET` | Separate random secret for GitHub Actions |
   | `TRANSLATE_CONCURRENCY` | Optional, normally `8` |
   | `TRANSLATE_TIMEOUT_SECONDS` | Optional, normally `4` |
   | `PERF_LOG` | Optional, normally `0` |

   Do not add `MIGRATION_DATABASE_URL` to Vercel unless there is a specific
   operational reason. Migrations run from a trusted operator or CI environment
   using the separate session/direct connection.
4. Deploy the project. With the Vercel CLI, the equivalent commands are:

   ```bash
   vercel login
   vercel link
   vercel env add BOT_TOKEN production
   vercel env add API_KEY production
   vercel env add DATABASE_URL production
   vercel env add TELEGRAM_WEBHOOK_SECRET production
   vercel env add SCHEDULED_NEWS_SECRET production
   vercel --prod
   ```

   Enter each value when prompted. Add optional variables the same way if you
   need to override their defaults.

Vercel Hobby has a 300-second function limit and can pause a project/team when
included usage is exceeded until the quota period resets. Keep the user count
small enough for one scheduled broadcast to finish inside that limit.

## 4. Register and verify the Telegram webhook

After the production deployment has a public HTTPS URL, run this from a trusted
machine. The `BOT_TOKEN` and `TELEGRAM_WEBHOOK_SECRET` values must match the
values configured in Vercel:

```bash
BOT_TOKEN="<bot-token>" \
TELEGRAM_WEBHOOK_SECRET="<same-vercel-secret>" \
python scripts/register_webhook.py \
  --service-url https://<deployment>.vercel.app
```

The command calls `setWebhook` for `/webhook`, sends only `message` and
`callback_query` updates, drops pending updates, and then calls
`getWebhookInfo`. Confirm that the printed URL is the deployed `/webhook` URL
and that Telegram reports no recent error.

The webhook endpoint rejects missing or incorrect
`X-Telegram-Bot-Api-Secret-Token` headers. The scheduled endpoint has a separate
`X-Cron-Secret` header and is not public without that secret.

## 5. Configure the GitHub Actions daily broadcast

The workflow at `.github/workflows/daily-scheduled-news.yml` runs at `04:30
UTC`, which is 08:00 Tehran time, and supports `workflow_dispatch`.

Add these repository secrets in GitHub under **Settings > Secrets and variables
> Actions > New repository secret**:

| Secret | Value |
| --- | --- |
| `SCHEDULED_NEWS_URL` | `https://<deployment>.vercel.app/send-scheduled-news` |
| `SCHEDULED_NEWS_SECRET` | The same value as Vercel's `SCHEDULED_NEWS_SECRET` |

The workflow sends `POST /send-scheduled-news` with `X-Cron-Secret` and fails
on non-2xx responses. To run it immediately or retry a missed run:

1. Open the repository's **Actions** tab.
2. Select **Daily scheduled news**.
3. Select **Run workflow**, choose the default branch, and confirm.

GitHub scheduled workflows can be delayed or dropped during load. In a public
repository, GitHub can disable a schedule after 60 days without repository
activity. GitHub Actions included compute is sufficient for this short daily
request, but the workflow is not an at-least-once delivery guarantee.

## 6. Local verification and incident checks

Run the complete PostgreSQL test suite against a dedicated throwaway database:

```bash
createdb -h localhost -p 5432 -U postgres newsbot_test
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/newsbot_test python -m pytest
```

Run the app locally with the `.env` values loaded:

```bash
uvicorn main:app --reload
```

For a webhook issue, run the registration command again and inspect
`getWebhookInfo`. For a scheduled-news issue, use the workflow's manual
dispatch and inspect the Vercel function logs. Never paste tokens or secret
values into logs, issues, or commits.
