# ADR-0005: Deploy the FastAPI webhook on Render Free

## Context

The project requires a public HTTPS endpoint for Telegram webhooks, Python/FastAPI
execution, and a deployment path that does not require a credit card. The Vercel
account could not be created because its automated verification blocked signup.

## Decision

Deploy the existing top-level `main:app` FastAPI application as a Render Free Web
Service. Render starts it with Uvicorn on `0.0.0.0:$PORT`; `render.yaml` records
the build, start, health-check, and non-secret defaults. Runtime secrets remain
environment variables configured in the Render dashboard. Supabase PostgreSQL
remains the only persistent runtime store, and GitHub Actions remains the daily
caller of `/send-scheduled-news`.

The service exposes an unauthenticated `GET /health` liveness endpoint for
Render, while `/webhook` and `/send-scheduled-news` retain their existing secret
headers. Webhook registration uses the Render `onrender.com` URL.

## Consequences

- No application rewrite or container is required; the current ASGI entrypoint
  runs directly on Render.
- The Free service sleeps after 15 minutes without inbound traffic and has a
  cold-start delay of about one minute. Telegram retries and the daily GitHub
  Actions request must tolerate that delay.
- The local filesystem is ephemeral. SQLite and local files must not be used for
  production state; the database remains Supabase PostgreSQL.
- Render Free provides 750 instance hours per workspace per month, enough for a
  single service running continuously, but free services may restart.
- Vercel-specific configuration is removed. Supabase migrations remain an
  out-of-band operator task.
