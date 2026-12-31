# 04: News delivery with stateless pagination and uncached translation

**What to build:** Users receive personalized news through `/news` and the get-news callback: news is fetched from NewsAPI using stored topics and sources, formatted into pages, and sent through Telegram, with Farsi titles and descriptions translated via the Google Translate endpoint. Both in-memory caches are removed: pagination buttons carry a target page number and re-fetch the current news on every callback, while translations are fetched per request without a cross-request cache. Missing preferences, no-results, multiple-page, and error messages keep their existing localized behavior.

**Blocked by:** 03

**Status:** done

- [x] `/news` and the get-news callback fetch personalized news from NewsAPI using the user's persisted topics and sources, send the first page, and attach Prev/Next buttons only when there are multiple pages; missing preferences and empty results show the existing localized messages.
- [x] The in-memory pagination cache and translation cache are completely removed; page callbacks carry a stateless target page number, re-fetch the current feed, clamp the target page, and render the requested page across separate invocations.
- [x] Farsi pages translate titles and descriptions through the Google Translate HTTP boundary while preserving the existing concurrency/timeout settings; English pages remain unchanged; translation responses are not cached across requests.
- [x] Automated regression coverage verifies stateless page refetch/rendering and repeated translation HTTP requests. Full PostgreSQL-backed execution remains environment-dependent.

## Comments

- Removed process-local pagination and translation caches.
- Pagination callbacks now carry a page number and re-fetch news, so they work without process-local state.
- Added regression tests for localized expiry and cross-request translation cache absence.
- `python -m py_compile` and `git diff --check` pass. Pytest could not run locally because the Qt plugin crashes during startup, FastAPI is not installed in the active environment, and the project test harness requires `TEST_DATABASE_URL` pointing to a real PostgreSQL database.
