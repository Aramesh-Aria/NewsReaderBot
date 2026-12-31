# ADR-0004: Remove In-Memory Caches for Serverless Compatibility

## Status
Accepted

## Context
The bot currently maintains two caches in process memory (RAM):
1. `_news_pagination_cache` — stores fetched news articles keyed by `chat_id:message_id` to support "Prev/Next" pagination buttons.
2. `_translation_cache` — stores translated text segments to avoid redundant Google Translate API calls.

In serverless (such as Vercel Functions or Google Cloud Functions), each request may run on a different instance with a fresh filesystem and memory space. In-memory caches are not shared between invocations and are lost after the function returns. Keeping them would cause stale or inconsistent state and provide no benefit across requests.

## Decision
Remove both in-memory caches entirely:
- Pagination: Buttons carry a stateless target page number. On each callback the
  bot re-fetches the user's current news from NewsAPI and renders that page;
  pagination does not depend on process-local state.
- Translation: Each translation request is sent to Google Translate without caching; acceptable because translation volume per request is small.

## Consequences

### Positive
- Simplifies code; eliminates memory growth and cache invalidation complexity.
- Safe for serverless where instance memory is ephemeral.
- No risk of serving stale translations or expired news pages across invocations.

### Negative
- Pagination callbacks perform another NewsAPI request, so the list can change
  slightly between pages and translation work may repeat. The buttons still
  work across separate HTTP invocations and instances.
- Slightly more Google Translate API calls (negligible cost for low-to-medium usage).

### Risks / Mitigations
- **Risk:** A later page may contain a different snapshot of the news feed.
  - **Mitigation:** Keep the page callback stateless and clamp requested page
    numbers to the newly fetched result set.
