# 08: Documentation and operator runbook

**What to build:** Updated repository documentation (README and agent/project notes) that describes the implemented serverless setup and gives a reproducible operator runbook: local development on Python 3.12, running tests against a PostgreSQL test database, applying Alembic migrations out-of-band with a separate connection, deploying to Vercel Hobby without a credit card, setting Vercel environment variables/secrets, running the webhook registration command, and configuring GitHub repository secrets and manual workflow dispatch. Stale commands and the rejected Google Cloud/Cloud Run target are removed.

**Blocked by:** 07

**Status:** done

- [x] README and agent/project notes accurately describe the implemented architecture: FastAPI webhook/broadcast service as a Vercel Function on Python 3.12, Supabase PostgreSQL through the transaction pooler, GitHub Actions daily cron, Vercel environment variables for secrets, and removal of Polling, JobQueue, and both in-memory caches.
- [x] Every documented command exists and matches the repository: local run/dev, test command with the PostgreSQL test database variable, out-of-band Alembic migration command, webhook registration command, and GitHub workflow manual dispatch.
- [x] Stale or incorrect documentation is removed or corrected, including nonexistent setup/test-database commands, old Google Cloud references, and the old every-4-hours schedule copy.
- [x] All required environment variables and secrets are listed with where each is configured (Vercel Secret environment variables, GitHub repository secrets), and the docs state that nothing sensitive is committed.
- [x] Free-tier caveats are documented: Vercel Hobby 300-second function limit and allowance pause behavior, Supabase Free pausing after inactivity and lack of automatic backups, and GitHub Actions included compute.

## Comments

- Rewrote `README.md` in English and added `docs/operator-runbook.md` with local, Supabase, Vercel, webhook, and GitHub Actions procedures.
- Expanded `.env_example` with all required runtime, migration, webhook, scheduled-news, and optional tuning variables using non-secret placeholders.
- Synchronized `AGENTS.md` and `context.md` with the implemented serverless architecture. No secrets were added.
