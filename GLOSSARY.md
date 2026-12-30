# NewsReaderBot — Glossary

Canonical domain vocabulary. This file contains **no implementation details**.

- **Telegram Bot:** A program that communicates with users through the Telegram Bot API, receiving and sending messages.
- **Polling:** A Telegram update-delivery mode where the bot repeatedly asks Telegram "are there any new updates?" (`getUpdates`). Requires a continuously running process.
- **Webhook:** A Telegram update-delivery mode where Telegram sends an HTTPS request to a configured endpoint whenever an update occurs. The bot runs only when a request arrives.
- **Serverless:** An execution model where code runs only in response to events/requests; no persistent process is kept alive between requests.
- **Cloud Function:** An event-driven serverless function hosted on a cloud platform (e.g. Google Cloud Functions).
- **Vercel Function:** A serverless HTTP function hosted on Vercel; the deployment shape used in this project's target architecture (free Hobby plan, no credit card required).
- **Endpoint:** A URL exposed by a web service to receive requests.
- **Supabase:** A cloud platform providing a hosted PostgreSQL database, auth, and storage.
- **PostgreSQL:** A relational database management system (RDBMS).
- **Alembic:** A schema-migration tool for Python/SQLAlchemy.
- **Cron job:** A scheduled task that runs periodically (e.g. every 24 hours).
- **GitHub Actions:** GitHub's CI/CD system, which can run workflows on a `schedule` trigger.
- **In-memory cache:** Temporary data stored in process RAM; valid only for the lifetime of the process.
- **Pagination:** Splitting long lists (e.g. news items) into pages for step-by-step display.
