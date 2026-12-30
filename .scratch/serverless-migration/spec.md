Status: ready-for-agent

# Serverless Migration: Telegram Webhook on Vercel + Supabase PostgreSQL + GitHub Actions Cron

## Problem Statement

The NewsReaderBot currently runs as a long-running Polling process on a virtual private server. It requires a paid 24/7 server, uses a local SQLite or VPS PostgreSQL database, keeps pagination and translation state in process memory, and schedules automatic news delivery with an in-process JobQueue. The owner wants the bot to run serverlessly on free/managed tiers so there is no server to maintain and no recurring hosting cost, **without a credit card or billing account** (Google Cloud is therefore not usable because it requires a billing account and payment method even for free-tier usage).

## Solution

Deliver the Telegram Bot as a request-driven serverless FastAPI ASGI application on **Vercel Functions (free Hobby plan, no credit card)** that exposes a Telegram Webhook endpoint and a secret-protected scheduled-news endpoint. Keep all user and preference state in a fresh Supabase PostgreSQL Free database, remove in-memory caches and JobQueue, update the `/start` welcome message to describe the new once-daily delivery schedule, register the Webhook automatically after deployment, and trigger the daily news broadcast from a GitHub Actions cron workflow. Preserve all existing user-facing commands, callback menus, bilingual English/Farsi behavior, news fetching, and translation.

## User Stories

1. As a Telegram user, I want to send `/start` and receive the language selection prompt, so that I can register and choose my language even though the bot now runs serverlessly.
2. As a Telegram user, I want the bot to remember my chosen language in PostgreSQL, so that all messages and scheduled news remain in my language across separate invocations.
3. As a Telegram user, I want the existing commands (`/help`, `/info`, `/news`, `/topics`, `/sources`, `/language`, `/delete`) to keep working through the Webhook, so that migrating the hosting model does not change how I use the bot.
4. As a Telegram user, I want the two-level topic and source category menus with inline buttons to keep working, so that I can enable or disable topics and sources as before.
5. As a Telegram user, I want my enabled topics and sources stored in PostgreSQL, so that my preferences survive serverless cold starts and separate invocations.
6. As a Telegram user, I want `/news` to fetch personalized news from NewsAPI and show the first page, so that I can read the latest news on demand.
7. As a Telegram user, I want pagination buttons (`Prev`/`Next`) to show a clear localized "list expired, send /news again" answer when the page state is not available, instead of crashing or failing silently, so that pagination remains understandable without a persistent cache.
8. As a Farsi-speaking Telegram user, I want news titles and descriptions translated to Farsi without relying on an in-memory translation cache, so that I still receive translated content after the migration.
9. As an English-speaking Telegram user, I want news titles, descriptions, links, and labels in English, so that my experience stays unchanged.
10. As a Telegram user, I want `/info` to show my enabled topics/sources and action buttons in my language, so that I can review my current preferences.
11. As a Telegram user, I want `/delete` and its confirm/cancel flow to delete all of my data from PostgreSQL, so that I can revoke my registration.
12. As a Telegram user, I want plain text messages to receive the existing help suggestion in my language, so that response behavior stays consistent.
13. As a Telegram user, I want the bot to create my user record on `/start` when I do not exist, so that registration works on a fresh empty database.
14. As a Telegram user, I want automatic personalized news delivered to me once per day, so that I receive news without running `/news` manually.
15. As an English-speaking Telegram user, I want scheduled news delivered in English using my current preferences, so that the daily broadcast is personalized.
16. As a Farsi-speaking Telegram user, I want scheduled news delivered in Farsi with translation using my current preferences, so that the daily broadcast is personalized.
17. As a Telegram user, I want changing language via `/language` or the language buttons to persist, so that future interactions and broadcasts use the new language.
18. As the bot owner, I want Telegram updates delivered via Webhook to an HTTPS endpoint instead of Polling, so that the bot can run on a serverless platform with no 24/7 process.
19. As the bot owner, I want the Webhook endpoint to accept Telegram updates at a public Vercel HTTPS URL, so that Telegram can deliver messages and callback queries.
20. As the bot owner, I want the Webhook endpoint to reject requests with a missing or wrong `X-Telegram-Bot-Api-Secret-Token`, so that unauthorized callers cannot inject fake updates.
21. As the bot owner, I want the Webhook endpoint to reject malformed JSON or invalid Update payloads with a 4xx status and return 200 only after processing completes, so that Telegram retries failed deliveries without losing completed work.
22. As the bot owner, I want the service to initialize `python-telegram-bot` without an Updater or JobQueue and reuse the initialized Application across warm invocations, so that Webhook processing works after cold starts.
23. As the bot owner, I want Polling (`run_polling`/`getUpdates`) removed from the runtime path, so that Polling and Webhook never conflict.
24. As the bot owner, I want a repeatable automation to call `setWebhook` with the service URL, secret token, allowed updates (`message`, `callback_query`), and `drop_pending_updates`, so that Webhook registration is automatic and safe to re-run.
25. As the bot owner, I want to verify Webhook status with `getWebhookInfo` after registration, so that I can confirm pending updates and errors.
26. As the bot owner, I want JobQueue scheduling removed and replaced by a secret-protected scheduled-news endpoint, so that no long-running background scheduler is required.
27. As the bot owner, I want the scheduled-news endpoint to reject missing or wrong cron secrets, so that only my GitHub Actions workflow can trigger broadcasts.
28. As the bot owner, I want the scheduled-news endpoint to send personalized news to all users, respect each user's language and preferences, isolate per-user failures, and return a summary, so that one bad user does not abort the whole broadcast.
29. As the bot owner, I want scheduled news frequency changed from every 4 hours to once per day, so that it fits the free scheduling mechanism.
30. As the bot owner, I want a daily GitHub Actions workflow that calls the scheduled-news endpoint using repository secrets and supports manual dispatch, so that broadcasts run without a server and can be retried manually.
31. As the bot owner, I want the service deployed as a Vercel Function on the free Hobby plan with a supported Python 3.12 runtime, no credit card or billing account, so that it stays within the free tier and is usable without payment details.
32. As the bot owner, I want the service to connect to Supabase PostgreSQL through the shared pooler in transaction mode with a module-scoped engine, pool size 1, and SSL required, so that serverless instances do not exhaust database connections.
33. As the bot owner, I want Alembic migrations to run out-of-band against the fresh Supabase database and create the `users`, `user_sources`, and `user_topics` schema, so that the database matches the models before deployment.
34. As the bot owner, I want secrets (`BOT_TOKEN`, `API_KEY`, `DATABASE_URL`, Webhook secret, scheduled-news secret) stored as encrypted Vercel environment variables (Secret type), and GitHub secrets for the cron workflow, so that no credentials are committed.
35. As the bot owner, I want the bot to operate without recurring cost and without a credit card within the free allowances of Vercel Hobby, Supabase Free, and GitHub Actions included compute, so that the migration stays free.
36. As a developer, I want automated tests at the HTTP boundary of the FastAPI service covering both endpoints, so that auth, update handling, and broadcast behavior are verified externally.
37. As a developer, I want tests to use a real PostgreSQL test database with Alembic migrations applied, so that database behavior matches the Supabase schema and avoids SQLite-only behavior.
38. As a developer, I want external HTTP services (Telegram Bot API, NewsAPI, Google Translate) stubbed only at their boundary with contract-accurate responses, so that tests are deterministic and not coupled to implementation internals.
39. As a developer, I want a migration verification test that applies all Alembic migrations to an empty PostgreSQL database, so that the fresh database setup is proven.
40. As a developer, I want pytest and test dependencies added and the ignore rules fixed so test files are no longer ignored, so that tests can be committed and maintained.
41. As a developer, I want documented steps for local development, migrations, deployment, secret setup, and Webhook registration, so that another session can reproduce the serverless setup.
42. As a Telegram user, I want the `/start` welcome message to say news is sent automatically once per day at 08:00 Tehran time instead of the removed every-4-hours schedule, so that the bot's instructions match its actual behavior.

## Implementation Decisions

### Runtime and deployment
- Deployment target is a **Vercel Function on the Vercel Hobby plan** (free, no credit card/payment method), serving a **FastAPI ASGI application** on **Python 3.12** (the Vercel default; supported versions are 3.12–3.15, and 3.11 is not offered). Expose a top-level `app` from a Vercel-supported entrypoint with dependencies in `requirements.txt`; no container, `$PORT` server, Cloud Build, Artifact Registry, Secret Manager, or Google Cloud billing account is used.
- Google Cloud was rejected because its Free Tier requires a billing account and payment method even for free usage; dropping FastAPI for a plain Functions Framework function would not remove that requirement.
- The app is publicly reachable at a `https://<deployment>.vercel.app` HTTPS URL (automatic TLS) because Telegram and GitHub Actions do not present Vercel credentials. Each endpoint is protected by its own shared-secret header.
- Vercel Hobby free included usage per month (no card; exceeding limits can pause the project/team until quotas reset, usually 30 days): 1,000,000 function invocations, 4 Active CPU-hours, 360 GB-hours Provisioned Memory, 100 GB Fast Data Transfer, 10 GB Fast Origin Transfer; function limits: 300 seconds maximum duration (default and maximum), 2 GB max memory, 500 MB uncompressed Python bundle, default region `iad1` (configurable).
- Fluid compute is enabled by default on Vercel and may run multiple invocations concurrently in one warm instance. Serialize update/broadcast processing per instance with an `asyncio` lock (effectively concurrency 1 per instance) and keep no mutable per-request state in memory besides the initialized Telegram Application and SQLAlchemy engine; cross-instance state lives in PostgreSQL.
- The scheduled broadcast must complete within Vercel's 300-second function maximum; expected personal user counts fit, and the GitHub Actions call uses a timeout bounded accordingly.
- Local development runs the same FastAPI app with an ASGI dev server (or `vercel dev`); Polling mode is removed from the runtime path.

### Telegram Webhook endpoint
- API contract: `POST /webhook` accepts a Telegram Update JSON body. Every request must carry `X-Telegram-Bot-Api-Secret-Token` equal to `TELEGRAM_WEBHOOK_SECRET` (constant-time comparison). Missing or wrong token returns 403 without processing; malformed JSON or invalid Update returns 400.
- A valid update is decoded with `python-telegram-bot` v20.6 and processed via the initialized `Application.process_update`, awaited fully before the response. Return 200 after processing completes; on processing failure return 500 and log without exposing secrets, so Telegram retries.
- The Telegram Application is built with `.updater(None)` and `.job_queue(None)`; the job-queue extra dependency is no longer needed. The Application is initialized once per warm Vercel function instance at ASGI startup/lifespan (initialization performs a Telegram `getMe` call) and reused; `post_init` is not relied on. Handlers remain awaited/blocking; no detached background work outlives the response; per-instance processing is serialized with an `asyncio` lock.
- Webhook registration is automated in the deployment flow: call `setWebhook` with `<service-url>/webhook`, `secret_token`, `allowed_updates=["message","callback_query"]`, and `drop_pending_updates=true`, then check `getWebhookInfo`. The operation is idempotent and safe to re-run. Polling settings (`drop_pending_updates`, allowed updates) move into the `setWebhook` call.

### Scheduled news endpoint and GitHub Actions cron
- API contract: `POST /send-scheduled-news` requires header `X-Cron-Secret` equal to `SCHEDULED_NEWS_SECRET` (constant-time comparison); missing or wrong secret returns 403. On success it loads all users, sends personalized news to each using existing news-fetching/formatting/translation behavior and each user's language/preferences, continues after per-user failures with logging, and returns 200 with a JSON summary of users/sent/failed counts. Fatal failures (for example database unavailable) return 500 so the workflow fails visibly. All sends finish before the response and within the 300-second Vercel function limit.
- The old in-process JobQueue scheduling and 4-hour cadence are removed; scheduled delivery becomes once daily as agreed.
- A GitHub Actions scheduled workflow runs daily at 08:00 Tehran time = 04:30 UTC (minute 30 avoids the start-of-hour load window) on the default branch, plus manual `workflow_dispatch`. It invokes the endpoint with `curl` failing on non-2xx, using repository secrets for the endpoint URL and cron secret passed via environment variables (secrets cannot be used directly in `if:` expressions), and a timeout bounded below the Vercel 300-second function limit. Schedule delays/drops are possible and there is no automatic retry; manual dispatch covers retries. In a public repository, scheduled workflows disable after 60 days without repository activity.
- GitHub Free included compute is `$12 USD`/month (equivalent to 2,000 standard Linux 2-core minutes at `$0.006/min`), not a fixed minute quota, and requires no credit card unless included compute is exceeded; ~30 short daily runs use a negligible fraction.

### User-facing behavior and cache removal
- Remove both in-memory caches from the Telegram Bot process: the pagination cache and translation cache. Translation runs per request through the existing Google Translate HTTP call, keeping the existing concurrency/timeout settings.
- Pagination callbacks (`news:prev`, `news:next`) no longer have cross-invocation state: when the list state is absent, the bot answers with the existing localized "list expired, send /news again" message. The news list is not persisted in the database.
- Update the `/start` welcome message in both languages to describe once-daily delivery at 08:00 Tehran time instead of the old every-4-hours schedule (removing the six-times list). Preserve all other commands, callback data, reply/button flows, bilingual messages, categories, topic/source toggles, language selection, delete flow, and news formatting/translation behavior. No other new user-facing features.

### Database (Supabase PostgreSQL)
- Use a fresh Supabase PostgreSQL database on the Free plan (no credit card required); no data is migrated from the old VPS or SQLite. Existing models and Alembic migrations are the source of truth; migrations run from scratch to create `users`, `user_sources`, and `user_topics`.
- Runtime connection string uses Supabase's shared pooler in transaction mode (host `aws-[index]-[region].pooler.supabase.com`, port 6543, IPv4, user `postgres.[project-ref]`, `sslmode=require`). The SQLAlchemy engine is created once at module scope and reused across warm Vercel invocations with pool size 1, no overflow, and `pool_pre_ping`; ensure psycopg2 does not rely on server-side prepared statements under transaction pooling.
- Migrations run out-of-band (operator/CI) using a separate migration connection string (shared pooler session mode on port 5432 IPv4, or direct connection where IPv6 is reachable), never at application startup. Remove automatic startup migration behavior from the deployed service and keep table creation out of production.
- Recorded Free-plan constraints: 500 MB database, 60 database max connections / 200 pooler max clients, pause after 7 days of low activity (daily cron produces database activity, likely sufficient but no published exact threshold), no automatic backups, no PITR, no documented high availability.

### Configuration and secrets
- Vercel requires environment values `BOT_TOKEN`, `API_KEY`, `DATABASE_URL`, `TELEGRAM_WEBHOOK_SECRET`, `SCHEDULED_NEWS_SECRET`; optional existing tuning: `TRANSLATE_CONCURRENCY`, `TRANSLATE_TIMEOUT_SECONDS`, `PERF_LOG`.
- Sensitive values are stored as Vercel environment variables of type Secret (encrypted at rest, write-only after saving); non-sensitive tuning may be Config variables. Combined environment variable budget is 64 KB per deployment. No Google Secret Manager is used. Secrets are never committed; `.env` stays ignored.
- `TELEGRAM_WEBHOOK_SECRET` uses only `A-Za-z0-9_-`, length 1–256 (a random 32+ character value), and is identical in `setWebhook` and Vercel.
- GitHub repository secrets hold the scheduled-news URL and cron secret.

### Dependencies and documentation
- Add FastAPI and pytest/test tooling. An ASGI server is not required by the Vercel runtime (local dev may use `vercel dev` or uvicorn). Remove the `job-queue` extra. Verify pinned dependencies on Python 3.12 and upgrade only what is required for compatibility.
- Fix repository ignore rules so test files can be committed (currently test patterns are ignored).
- Update repository documentation (README and agent notes) to replace stale setup instructions and the rejected Google Cloud/Cloud Run target with local dev, tests, out-of-band migrations, Vercel deployment/env setup, Webhook registration, and GitHub Actions cron instructions.

## Testing Decisions

- Good tests verify external behavior through public interfaces and use independent expected values (from the spec or known literals), not assertions recomputed the same way as the code. Internal collaborators are not mocked; only external HTTP boundaries (Telegram Bot API, NewsAPI, Google Translate) are stubbed with response shapes matching their real API contracts. Tests run against a real PostgreSQL test database with Alembic migrations applied rather than SQLite.
- There are no existing tests or test configuration in this repository; this spec introduces pytest and the first test suite. The ignore rules currently exclude test files and must be fixed.
- **Seam 1 — HTTP/ASGI boundary of the serverless FastAPI service.** Test `POST /webhook` and `POST /send-scheduled-news` through the app's HTTP interface with a real PostgreSQL test database and stubbed external HTTP services:
  - Webhook auth: missing/wrong secret returns 403 and does not process; malformed or non-Update payload returns 400; valid Update returns 200 only after processing.
  - Update flows end-to-end: `/start` registration, language prompt, and updated welcome message mentioning once-daily 08:00 Tehran delivery (not the old 4-hour cadence); language selection callback; `/help`, `/info`, `/topics` category menu and topic toggle persisted in PostgreSQL; `/sources` category menu and source toggle persisted; `/news` fetch + translation + send + pagination expiry answer; `/delete` confirm/cancel; plain text response; English and Farsi message variants.
  - Scheduled news auth: missing/wrong cron secret returns 403; valid secret broadcasts to all users once respecting language/preferences; per-user failure is isolated and counted; fatal failure returns 500; response summary contains counts.
- **Seam 2 — Alembic migration verification.** Run `alembic upgrade head` against an empty PostgreSQL test database and verify the expected tables, columns, constraints, and indexes for `users`, `user_sources`, and `user_topics` exist and match the models.
- Not covered by automated tests (verified manually after deployment): real Vercel deployment and Vercel environment-variable injection, real Telegram Webhook delivery and retry behavior, Supabase pooler/network behavior from Vercel, GitHub Actions schedule trigger, and Vercel Fluid concurrent-invocation behavior.

## Out of Scope

- Migrating existing user/preference data from the old VPS PostgreSQL or local SQLite; the new database starts empty.
- New bot features, new commands, new topic/source categories, or UI/UX changes beyond the welcome-message schedule text update.
- Persisting news pagination state across invocations (database or external cache) or re-fetching news to reconstruct the previous page; the expiry response is accepted.
- Async conversion of the NewsFetcher or replacing NewsAPI/Google Translate, and restoring a translation cache.
- Automatic database backups, PITR, or Supabase paid-plan features; manual backup tooling.
- Custom domains, custom TLS certificates, or Vercel/Google IAM/OIDC authentication for the cron endpoint beyond the shared secret.
- Automatic retry of dropped/delayed GitHub Actions scheduled runs beyond manual `workflow_dispatch`.
- Keeping Polling as a supported production mode or supporting multi-instance shared in-memory state.
- Paid Vercel, Supabase, or GitHub plans/usage, Google Cloud, or requiring a credit card or billing account.

## Further Notes

- Primary-source facts and citations are recorded in `docs/research/vercel-free-tier-facts.md` and `docs/research/serverless-deployment-facts.md`; ADR-0001 (Vercel Hobby + FastAPI, Python 3.12), ADR-0002 (Supabase Free), and ADR-0003 (GitHub Actions cron endpoint wording) were amended. ADR-0004 is unchanged.
- All remaining services were audited for credit-card requirements: Vercel Hobby is free with no billing cycles/card (only Pro upgrades require card details), Supabase Free requires no card, and GitHub Actions included compute blocks usage rather than billing when no payment method is attached. The fallback Render Free web service (no card, sleeps after 15 minutes idle, ~1 minute cold start) was considered and rejected for Telegram webhook responsiveness.
- Items still needing verification during implementation: Telegram Webhook retry count/backoff (not published), psycopg2 prepared-statement behavior with Supabase transaction pooler, Vercel-to-Supabase pooler IPv4 connectivity, dependency compatibility with Python 3.12, Vercel Fluid concurrent-invocation behavior with the per-instance lock, Hobby pause/quota recovery details, and private-repository scheduled workflow inactivity behavior.
- Cold starts add latency because initializing the Telegram Application calls Telegram `getMe`; warm instances reuse the initialized Application.
- Telegram may retry updates on non-2xx responses; returning 200 only after processing minimizes duplicates, and toggles are not idempotent, so duplicate delivery remains a residual risk.
- Vercel Hobby's 300-second maximum function duration caps a single scheduled broadcast; large user counts would require splitting or a different design later.
