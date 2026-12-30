# ADR-0001: Move from Polling to Serverless Webhook on Vercel with FastAPI

## Status
Accepted (amended 2026-12-30 after primary-source research and the no-credit-card constraint)

## Context
The NewsReaderBot currently runs on a VPS using `python-telegram-bot` polling mode (`run_polling`). This requires a long-running process that continuously asks Telegram for new updates (`getUpdates`). The user wants to migrate to a serverless model to reduce hosting costs and eliminate the need for a 24/7 virtual server.

Telegram offers two update delivery methods:
- **Polling:** Bot repeatedly queries Telegram. Requires a persistent process.
- **Webhook:** Telegram pushes updates to an HTTPS endpoint. Bot runs only when a request arrives.

Research findings:
- Google Cloud Free Tier requires a billing account, and Free Trial signup requires a credit card or other payment method. Cloud Run services and Cloud Run functions both inherit this requirement; using a plain Functions Framework function instead of FastAPI does not avoid it. The owner has no credit card, so Google Cloud is rejected. See `docs/research/serverless-deployment-facts.md`.
- The no-card alternative is **Vercel Hobby + FastAPI**: the Hobby plan is free with no billing cycles/credit card requirement, Vercel's Python runtime natively runs FastAPI ASGI apps as Vercel Functions, and production deployments get a public HTTPS `*.vercel.app` URL with TLS. Python versions available on Vercel are 3.12 (default), 3.13, 3.14, and 3.15; 3.11 is not offered.
- Vercel Hobby monthly included usage: 1,000,000 function invocations, 4 Active CPU-hours, 360 GB-hours of Provisioned Memory, 100 GB Fast Data Transfer, and a maximum function duration of 300 seconds (2 GB max memory, 500 MB Python bundle). Fluid compute is enabled by default and can run multiple invocations concurrently inside one instance; environment variables are encrypted at rest and can be marked Secret. See `docs/research/vercel-free-tier-facts.md`.
- Supabase Free and GitHub Actions included usage do not require a credit card either (ADR-0002, ADR-0003).

## Decision
Migrate the bot from polling mode to webhook mode served by a **FastAPI ASGI application deployed as a Vercel Function on the Vercel Hobby plan** (free, no credit card). Pin Python 3.12 and expose the FastAPI `app` from a Vercel-supported entrypoint with dependencies in `requirements.txt`. No container, container registry, Cloud Build, Secret Manager, or Google Cloud billing account is used.

Telegram will push updates to the public HTTPS `https://<deployment>/webhook` endpoint; the endpoint validates Telegram's `X-Telegram-Bot-Api-Secret-Token` header (configured via `setWebhook` `secret_token`). A separate secret-protected endpoint serves the daily scheduled broadcast triggered by GitHub Actions (ADR-0003) and must complete within Vercel Hobby's 300-second function maximum.

The service uses `python-telegram-bot` v20.6 without an `Updater` or `JobQueue`: the `Application` is built with `updater(None)` and `job_queue(None)`, initialized once per warm function instance in the ASGI lifespan (initialization performs a Telegram `getMe` call), and reused. Because Vercel Fluid compute may run concurrent invocations in one instance, request/update/broadcast processing is serialized per instance with an `asyncio` lock; no mutable per-request state is kept in memory. Each update is processed with awaited `process_update()` before the HTTP response returns.

## Consequences

### Positive
- No need for a 24/7 VPS; serverless execution only when updates or the cron trigger arrive.
- No credit card, billing account, container build pipeline, or Secret Manager required: Vercel Hobby, Supabase Free, and GitHub Actions included compute fit the no-card constraint.
- Hobby included usage (1M invocations, 4 Active CPU-hours, 360 GB-hours Provisioned Memory/month) is ample for a small personal bot.
- FastAPI is supported natively through Vercel's Python runtime; Vercel environment variables (encrypted at rest, Secret type) replace Secret Manager.
- The public endpoint is protected by Telegram's secret token header and the scheduled endpoint by its cron secret.

### Negative
- Hobby usage exceeding included allowances can pause the project/team until the quota period resets (usually 30 days); no overage billing.
- Vercel Hobby maximum function duration is 300 seconds, limiting a single scheduled broadcast; expected small user counts fit, larger ones need later splitting.
- Fluid compute may share one instance across concurrent invocations; correctness relies on the per-instance serialization lock and keeping state in PostgreSQL.
- Loss of long-lived in-memory state between requests (pagination cache and translation cache removed per ADR-0004).
- `JobQueue` cannot be used for scheduled news; replaced by an external cron (ADR-0003).
- Cold starts add latency; `Application.initialize()` calls Telegram `getMe` on a fresh instance.
- Existing Python 3.8-era dependencies must be verified/upgraded on Python 3.12.
- Vercel's Hobby plan is intended for personal/non-commercial use; this bot is personal.

### Risks / Mitigations
- **Risk:** Webhook URL must be registered with Telegram via `setWebhook`.
  - **Mitigation:** Automate `setWebhook` (with `secret_token`, `allowed_updates=["message","callback_query"]`, `drop_pending_updates=true`) in the deployment flow; verify with `getWebhookInfo`.
- **Risk:** Detached handler work is lost after the HTTP response (Vercel functions must finish work before responding).
  - **Mitigation:** Keep handlers awaited/blocking; return 200 only after processing completes; return non-2XX on failure so Telegram retries.
- **Risk:** Concurrent invocations in one Fluid instance share the PTB Application/SQLAlchemy engine.
  - **Mitigation:** Serialize processing per instance with an `asyncio` lock; keep no mutable per-request state in memory; use Supabase pool size 1 per instance (ADR-0002).
- **Risk:** Daily broadcast exceeds the 300-second Hobby function limit.
  - **Mitigation:** Target small personal user counts; keep request handling sequential; if the user base grows, split the broadcast or move to a background/workflow design later.
- **Risk:** Vercel Hobby account/project pause on exceeding usage limits.
  - **Mitigation:** Monitor Vercel usage; ~30 daily cron calls and low webhook traffic are far below included usage.
