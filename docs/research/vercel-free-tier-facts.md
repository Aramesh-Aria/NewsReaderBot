# Vercel Free-Tier Research: No-Credit-Card Serverless Deployment

**Research date:** 2026-12-30
**Scope:** Replacement for the rejected Google Cloud Run/Cloud Functions target in ADR-0001 because the owner has no credit card or Google Cloud billing account. Vercel documentation and pricing pages were fetched on 2026-12-30 (text rendering via `r.jina.ai`); Supabase pricing was fetched directly; GitHub Actions and GCP facts are recorded in `docs/research/serverless-deployment-facts.md`.

## Why Google Cloud is rejected

- Google Cloud requires a billing account to access the Free Tier, and Free Trial signup requires a credit card or other payment method. Cloud Run services and Cloud Run functions are Google Cloud products and inherit that requirement. ([Google Cloud Free features](https://docs.cloud.google.com/free/docs/free-cloud-features); [archived](https://web.archive.org/web/20261221171039/https://docs.cloud.google.com/free/docs/free-cloud-features); recorded in `serverless-deployment-facts.md`.)
- Removing FastAPI and using a plain Functions Framework function would not remove the billing account/credit-card requirement; it is a Google Cloud-wide requirement, not a FastAPI-specific one.
- Therefore the no-card option must change hosting platform while keeping the FastAPI ASGI application.

## Vercel Hobby plan

- The Hobby plan is **free** and is described as having **no billing cycles**; paid Pro upgrades and the Pro free trial are where card details are required in the docs. ([Vercel Hobby plan](https://vercel.com/docs/plans/hobby))
- Hobby included usage per month ([Vercel Hobby plan](https://vercel.com/docs/plans/hobby); [Vercel pricing](https://vercel.com/pricing)):
  - Function Invocations: **1,000,000**
  - Fluid Active CPU: **4 CPU-hours**
  - Fluid Provisioned Memory: **360 GB-hours**
  - Fast Data Transfer: **100 GB**
  - Fast Origin Transfer: **10 GB**
  - CDN Requests: **1,000,000**
  - Deployments: **100 per day**
  - Runtime logs: **1 hour** retention
- In most cases, exceeding Hobby usage limits pauses the affected usage (and can pause deployments/team) until 30 days have passed; some limits use shorter pause periods. ([Vercel Hobby plan](https://vercel.com/docs/plans/hobby); [Vercel Functions pricing](https://vercel.com/docs/functions/usage-and-pricing))
- Active CPU is billed only while code runs; waiting on database/HTTP I/O does not count as Active CPU. Provisioned Memory accrues while a request is in progress. ([Vercel Functions pricing](https://vercel.com/docs/functions/usage-and-pricing))

## FastAPI and Python runtime

- Vercel's Python runtime runs **ASGI** and WSGI applications as a Vercel Function. FastAPI is detected from the `fastapi` dependency in `requirements.txt`, `pyproject.toml`, or `Pipfile`, and the app is exposed as a single Vercel Function. ([Using the Python Runtime](https://vercel.com/docs/functions/runtimes/python); [Deploy a FastAPI App on Vercel](https://vercel.com/docs/frameworks/backend/fastapi))
- The FastAPI app must be a top-level `app` in a supported entrypoint filename (`app.py`, `index.py`, `server.py`, `main.py`, `wsgi.py`, `asgi.py`, or under `src/`/`app/`), or configured via `tool.vercel.entrypoint`. Dependencies go in `requirements.txt`/`pyproject.toml`/`Pipfile`. ([Using the Python Runtime](https://vercel.com/docs/functions/runtimes/python); [Deploy a FastAPI App on Vercel](https://vercel.com/docs/frameworks/backend/fastapi))
- Supported Python versions are **3.12 (default), 3.13, 3.14, 3.15**; pin via `pyproject.toml`, `.python-version`, or `Pipfile.lock`. Python 3.11 is not listed for Vercel. ([Using the Python Runtime](https://vercel.com/docs/functions/runtimes/python))
- Python function bundle limit is **500 MB** uncompressed; Hobby function memory maximum is **2 GB**; Hobby maximum function duration is **300 seconds** (default and maximum); default region is `iad1` and is configurable. ([Vercel Functions limits](https://vercel.com/docs/functions/limitations); [Configuring Maximum Duration](https://vercel.com/docs/functions/configuring-functions/duration))
- Production deployments receive a public HTTPS URL (`*.vercel.app`) and automatic TLS/SSL; custom domains are optional. ([Vercel plans](https://vercel.com/docs/accounts/plans); [Vercel Hobby plan](https://vercel.com/docs/plans/hobby))

## Fluid compute and concurrency

- Fluid compute is enabled by default for new projects since **2025-04-23** and supports the Python runtime. It allows multiple invocations to share a single function instance and run **concurrently** in the same process/global state; it is configurable via the `fluid` property in `vercel.json` or the dashboard. ([Fluid compute](https://vercel.com/docs/fluid-compute); [vercel.json: fluid](https://vercel.com/docs/project-configuration/vercel-json#fluid))
- Implication: the FastAPI app must not rely on concurrency-unsafe shared state across simultaneous requests. Because `python-telegram-bot`'s `Application` and the SQLAlchemy engine are process-global, the service should serialize update/broadcast processing per instance (for example with an `asyncio` lock around request handling) so concurrent invocations in one warm instance execute one at a time.

## Environment variables and deployment

- Vercel encrypts environment variables at rest. Variables can be marked **Secret** (write-only after saving) or Config; they are set in the dashboard or CLI (`vercel env add`). Combined size is limited to **64 KB per deployment**. ([Environment variables](https://vercel.com/docs/environment-variables))
- Vercel builds/deploys from a Git integration or the Vercel CLI; no container registry, Cloud Build, or Secret Manager is needed. There is no `$PORT` server requirement for FastAPI: the Python runtime loads the ASGI `app`. ([Deploy a FastAPI App on Vercel](https://vercel.com/docs/frameworks/backend/fastapi))

## No-credit-card audit of remaining services

- **Supabase Free:** `$0` plan; free projects are paused after 1 week of inactivity; no automatic backups or PITR; no credit card is required for the Free plan. ([Supabase pricing](https://supabase.com/pricing); detailed facts in `serverless-deployment-facts.md`.)
- **GitHub Actions (Free):** included compute `$12 USD`/month (~2,000 standard Linux 2-core minutes at `$0.006/min`); if an account has no valid payment method, usage is blocked once included compute is consumed rather than billed. ~30 short daily workflow runs are negligible. ([GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions); recorded in `serverless-deployment-facts.md`.)
- **Telegram Bot API, NewsAPI.org, Google Translate endpoint:** existing free services; no new card requirement. The free `*.vercel.app` URL removes the need for a paid custom domain.
- **Fallback considered:** Render Free web services (no payment method required; 750 instance hours/month; spins down after 15 minutes idle; ~1 minute cold start). Not chosen because the ~1 minute cold start is poor for a Telegram webhook, and it is a sleeping web service rather than request-triggered functions. ([Render free docs](https://render.com/docs/free); [Render FAQ](https://render.com/docs/faq))

## Implications and unresolved items

- ADR-0001 is amended from Cloud Run to **Vercel Hobby + FastAPI on Python 3.12**; Vercel environment variables replace Secret Manager; per-instance serialization replaces Cloud Run concurrency 1; the 300-second Hobby function limit bounds the daily broadcast.
- Unverified here: actual Vercel Hobby signup flow (docs describe a free plan with no billing cycles and card details only for Pro upgrades, but signup was not run in this research); Vercel-to-Supabase pooler IPv4 connectivity; compatibility of pinned dependencies on Python 3.12; behavior of per-instance serialization under Fluid compute in production; region latency between Vercel and Supabase; Hobby personal/non-commercial terms suitability for this bot.
