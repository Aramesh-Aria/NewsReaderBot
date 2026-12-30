# 04: News delivery with pagination expiry and uncached translation

**What to build:** Users receive personalized news through `/news` and the get-news callback: news is fetched from NewsAPI using stored topics and sources, formatted into pages, and sent through Telegram, with Farsi titles and descriptions translated via the Google Translate endpoint. Both in-memory caches are removed: pagination state is not persisted across invocations, so Prev/Next callbacks answer with the existing localized "this news list expired, send /news again" message when state is absent, and translations are fetched per request without a cross-request cache. Missing preferences, no-results, multiple-page, and error messages keep their existing localized behavior.

**Blocked by:** 03

**Status:** ready-for-agent

- [ ] `/news` and the get-news callback fetch personalized news from NewsAPI using the user's persisted topics and sources, send the first page, and attach Prev/Next buttons only when there are multiple pages; missing preferences and empty results show the existing localized messages.
- [ ] The in-memory pagination cache and translation cache are completely removed; a Prev/Next callback has no stored list state available and answers with the localized "list expired, send /news again" message instead of crashing or showing another page.
- [ ] Farsi pages translate titles and descriptions through the Google Translate HTTP boundary while preserving the existing concurrency/timeout settings; English pages remain unchanged; translation responses are not cached across requests.
- [ ] Automated HTTP-boundary tests against real PostgreSQL with contract-accurate stubs for Telegram Bot API, NewsAPI, and Google Translate cover English/Farsi page content, pagination expiry behavior, and absence of cross-request translation caching.
