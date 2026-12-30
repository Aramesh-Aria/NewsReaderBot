# 06: Automated setWebhook registration and verification

**What to build:** A repeatable operator command that registers the deployed service's `/webhook` URL with Telegram using the shared webhook secret, the allowed update types (`message`, `callback_query`), and dropping pending updates, then queries and reports `getWebhookInfo` status. The command is safe to re-run, exits non-zero with a clear message on failure, and never prints the bot token or webhook secret.

**Blocked by:** 02

**Status:** done

- [x] The command reads the bot token, service URL, and webhook secret from environment/configuration (no committed secrets) and fails clearly when required values are missing or invalid.
- [x] It calls Telegram `setWebhook` with `<service-url>/webhook`, the configured `secret_token`, `allowed_updates` containing exactly `message` and `callback_query`, and `drop_pending_updates=true`; re-running it is idempotent.
- [x] It calls `getWebhookInfo` afterwards and reports webhook status (URL, pending update count, last error if any); a Telegram failure or non-success response exits non-zero and outputs no token or secret.
- [x] Automated tests through a contract-accurate stubbed Telegram Bot API boundary verify the setWebhook request payload, the getWebhookInfo call, success output/exit code, and failure handling without leaking secrets.

## Comments

- Implemented `NewsBot/webhook_registration.py` and the operator command at `scripts/register_webhook.py`.
- Added Telegram API boundary tests in `tests/test_webhook_registration.py`.
- Verified compilation, the stubbed registration flow, CLI help, and missing-configuration failure behavior. The repository pytest suite could not run because `TEST_DATABASE_URL` and a real PostgreSQL test database are not configured in this environment.
