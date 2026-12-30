# 03: Topics, sources, info, and account deletion flows over the webhook

**What to build:** Through the webhook, users can review their preferences with `/info`, browse `/topics` and `/sources` category menus, open categories, and enable or disable topics and sources with inline buttons; all choices persist in PostgreSQL and are visible in later separate invocations. Users can also delete all their data via `/delete` with confirm/cancel, and a deleted user starting again through the language prompt flow can re-register. All messages follow the stored language.

**Blocked by:** 02

**Status:** ready-for-agent

- [ ] `/info` shows the user's enabled topics and sources with the existing action buttons in the user's language, and reflects toggles made in earlier separate requests.
- [ ] `/topics` and `/sources` show the category menus; selecting a category shows its topics/sources with correct enabled status; toggling a topic or source persists in PostgreSQL and updates the category keyboard, `/info`, and subsequent requests.
- [ ] Navigation callbacks between topic/source menus and the get-news action work in both English and Farsi.
- [ ] `/delete` and the delete-data callback show the localized confirmation; confirm deletes the user and all preference rows; cancel keeps the data; a deleted user clicking a callback can re-register and is shown the language prompt.
- [ ] Automated HTTP-boundary tests against real PostgreSQL with a stubbed Telegram Bot API cover the English and Farsi flows and persistence across separate webhook invocations.
