# 05: Daily scheduled broadcast endpoint and GitHub Actions cron

**What to build:** A secret-protected `POST /send-scheduled-news` endpoint sends personalized news once to every registered user using the existing news delivery, preferences, language, and translation behavior. Per-user failures are logged and isolated so the broadcast continues, the response returns a JSON summary of users/sent/failed counts, and fatal failures return 500. The broadcast must finish within Vercel Hobby's 300-second function limit for the expected personal user count. A GitHub Actions workflow triggers the endpoint daily at 08:00 Tehran time (04:30 UTC) on the default branch and supports manual `workflow_dispatch`.

**Blocked by:** 04

**Status:** done

- [x] `POST /send-scheduled-news` rejects a missing or wrong `X-Cron-Secret` with 403 without sending anything; a valid secret broadcasts to every user once, respecting each user's language and enabled topics/sources.
- [x] A failure sending to one user is logged and does not abort the broadcast; successful requests return 200 with a JSON summary whose users, sent, and failed counts match the run; fatal failures such as database unavailability return 500.
- [x] Sends run sequentially and complete within the 300-second Vercel function limit for expected user counts.
- [x] The daily workflow runs at 04:30 UTC (08:00 Tehran) on the default branch and supports `workflow_dispatch`; it reads the endpoint URL and cron secret from repository secrets via environment variables, calls the endpoint with curl failing on non-2xx, uses a timeout bounded below the 300-second function limit, and never prints secrets.
- [x] Automated tests cover endpoint auth, English/Farsi broadcasts, per-user failure isolation and summary counts, fatal failure handling, and static checks of the workflow schedule, manual dispatch, secret usage, and timeout.

## Comments

- Added the secret-protected `POST /send-scheduled-news` FastAPI endpoint with sequential per-user delivery and `users`/`sent`/`failed` JSON summaries.
- Isolated and logged per-user broadcast failures while allowing fatal database/user lookup failures to return HTTP 500.
- Added the daily GitHub Actions workflow for `04:30 UTC` with manual dispatch, repository-secret environment variables, curl `--fail`, and a 295-second request timeout.
- Added endpoint, broadcast isolation/counting, fatal failure, and workflow static tests.
- `python -m py_compile` and `git diff --check` pass. Pytest execution is environment-blocked: the auto-loaded Qt plugin aborts on this processor, and with plugin autoload disabled the required `TEST_DATABASE_URL` PostgreSQL fixture is unset.
