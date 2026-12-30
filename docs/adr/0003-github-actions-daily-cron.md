# ADR-0003: Scheduled News Delivery via GitHub Actions Daily Cron

## Status
Accepted (amended 2026-12-30 after primary-source research)

## Context
The bot currently sends scheduled news to all users every 4 hours using `python-telegram-bot` JobQueue. In serverless mode, JobQueue does not work because there is no long-running process. The user wants to preserve automatic news delivery while staying within free-tier usage.

Research findings (see `docs/research/serverless-deployment-facts.md`):
- GitHub Actions `schedule` runs only on the default branch, uses UTC cron syntax by default (optional `timezone` is supported), has a minimum 5-minute interval, and can be delayed or dropped during high load (especially at the start of each hour).
- Scheduled workflows in **public** repositories are automatically disabled after 60 days without repository activity.
- GitHub Free now includes `$12 USD` of compute per month (equivalent to 2,000 standard Linux 2-core minutes at `$0.006/min`), not a fixed minute quota; standard runners in public repositories are free.
- Repository secrets are set via `gh secret set` and exposed to workflows via `${{ secrets.* }}` (not directly in `if:` expressions).

## Decision
Replace JobQueue with a GitHub Actions `schedule` workflow that runs once daily at 08:00 Tehran time (04:30 UTC; minute 30 avoids top-of-hour load contention) and also supports manual `workflow_dispatch`. The workflow calls a dedicated, secret-protected HTTP endpoint on the Vercel-deployed service (`POST /send-scheduled-news`) using `curl` with fail-on-error, a timeout bounded below the Vercel Hobby 300-second function limit (e.g. `--max-time 300` plus job timeout), and an `X-Cron-Secret` header stored in GitHub repository secrets (URL and secret). Both Vercel Hobby and GitHub Actions included compute require no credit card.

## Consequences

### Positive
- Only ~30 executions/month, a negligible fraction of included compute.
- Preserves automatic news delivery without a VPS or JobQueue.
- Simple to configure via repository secrets; manual dispatch allows immediate retry.

### Negative
- News freshness reduced from every 4 hours to once per day.
- One scheduled broadcast must fit within the Vercel Hobby 300-second function duration limit; very large user counts would need splitting.
- Schedule may be delayed or dropped under GitHub load; no documented automatic retry.
- If the repository is public and has no activity for 60 days, the scheduled workflow is disabled until re-enabled.
- If the endpoint is down, the daily broadcast is skipped unless manually re-run.

### Risks / Mitigations
- **Risk:** Daily cadence may be too slow for breaking news.
  - **Mitigation:** Users can still request news on-demand via `/news`.
- **Risk:** Missed or delayed scheduled runs.
  - **Mitigation:** Schedule at an off-hour minute; expose manual `workflow_dispatch`; monitor workflow failures.
- **Risk:** Endpoint abuse.
  - **Mitigation:** Validate `X-Cron-Secret` on every request and reject with 403.
