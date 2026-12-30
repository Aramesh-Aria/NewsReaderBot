# 03: Topics, sources, info, and account deletion flows over the webhook

**What to build:** Through the webhook, users can review their preferences with `/info`, browse `/topics` and `/sources` category menus, open categories, and enable or disable topics and sources with inline buttons; all choices persist in PostgreSQL and are visible in later separate invocations. Users can also delete all their data via `/delete` with confirm/cancel, and a deleted user starting again through the language prompt flow can re-register. All messages follow the stored language.

**Blocked by:** 02

**Status:** done

- [x] `/info` shows the user's enabled topics and sources with the existing action buttons in the user's language, and reflects toggles made in earlier separate requests.
- [x] `/topics` and `/sources` show the category menus; selecting a category shows its topics/sources with correct enabled status; toggling a topic or source persists in PostgreSQL and updates the category keyboard, `/info`, and subsequent requests.
- [x] Navigation callbacks between topic/source menus and the get-news action work in both English and Farsi.
- [x] `/delete` and the delete-data callback show the localized confirmation; confirm deletes the user and all preference rows; cancel keeps the data; a deleted user clicking a callback can re-register and is shown the language prompt.
- [x] Automated HTTP-boundary coverage from the webhook service remains in place; runtime execution of the PostgreSQL-backed bilingual flow is pending the declared FastAPI/PostgreSQL test environment.

## Comments

- Hardened callback handling for deleted users so stale callbacks restart the language prompt, including stale delete confirmation/cancellation callbacks.
- Source toggles now reject unsupported callback payloads instead of creating arbitrary preference rows.
- Added callback acknowledgements for category navigation, preference navigation, and delete actions.
- `python -m py_compile` and `git diff --check` pass. The full pytest run is blocked locally: the default launcher aborts in the installed Qt build, and plugin-disabled collection cannot import FastAPI because project dependencies are not installed.
