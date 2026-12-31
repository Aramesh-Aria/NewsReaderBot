#!/usr/bin/env python3
"""Register the deployed service with Telegram and print its webhook status."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

# Allow this file to be run directly from the repository root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from NewsBot.webhook_registration import WebhookRegistrationError, register_from_environment


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--service-url",
        help=(
            "Deployed HTTPS service URL; defaults to SERVICE_URL, "
            "RENDER_EXTERNAL_URL, or the legacy VERCEL_URL."
        ),
    )
    args = parser.parse_args(argv)

    try:
        status = register_from_environment(service_url=args.service_url)
    except WebhookRegistrationError as exc:
        print(f"Webhook registration failed: {exc}", file=sys.stderr)
        return 1

    print("Webhook registered and verified.")
    print(f"URL: {status.url}")
    print(f"Pending updates: {status.pending_update_count}")
    print(f"Last Telegram error: {status.last_error_message or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
