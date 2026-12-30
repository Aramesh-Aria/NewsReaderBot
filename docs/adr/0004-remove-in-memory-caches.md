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
- Pagination: If a user clicks "Next/Prev" after a new invocation, the bot informs them the list has expired and invites them to run `/news` again.
- Translation: Each translation request is sent to Google Translate without caching; acceptable because translation volume per request is small.

## Consequences

### Positive
- Simplifies code; eliminates memory growth and cache invalidation complexity.
- Safe for serverless where instance memory is ephemeral.
- No risk of serving stale translations or expired news pages across invocations.

### Negative
- Pagination buttons ("قبلی / بعدی") will not persist across separate HTTP invocations; user must re-run `/news` to browse news again.
- Slightly more Google Translate API calls (negligible cost for low-to-medium usage).

### Risks / Mitigations
- **Risk:** User confusion when pagination expires.
  - **Mitigation:** Clear UI message ("لیست منقضی شده، دوباره /news بزنید") and fast re-fetch path.
