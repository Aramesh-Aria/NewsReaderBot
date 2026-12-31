"""Register and verify the Telegram webhook for a deployed service."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Mapping, Optional
from urllib.parse import urlparse

import httpx


ALLOWED_UPDATES = ["message", "callback_query"]


class WebhookRegistrationError(RuntimeError):
    """A safe, user-facing error raised during webhook registration."""


@dataclass(frozen=True)
class WebhookStatus:
    url: str
    pending_update_count: int
    last_error_message: Optional[str]


def _required_value(name: str, value: Optional[str]) -> str:
    value = (value or "").strip()
    if not value:
        raise WebhookRegistrationError(f"{name} is required.")
    return value


def _service_webhook_url(service_url: str) -> str:
    service_url = _required_value("Service URL", service_url).rstrip("/")
    parsed = urlparse(service_url)
    if parsed.scheme != "https" or not parsed.netloc or parsed.query or parsed.fragment:
        raise WebhookRegistrationError(
            "Service URL must be an HTTPS URL without a query or fragment."
        )
    return f"{service_url}/webhook"


def _telegram_error(response: httpx.Response, operation: str) -> WebhookRegistrationError:
    # Do not include response text: Telegram errors can echo request data, and the
    # request URL itself contains the bot token.
    if response.status_code >= 400:
        return WebhookRegistrationError(
            f"Telegram {operation} failed with HTTP status {response.status_code}."
        )
    return WebhookRegistrationError(f"Telegram {operation} returned an unsuccessful response.")


def _call_telegram(
    client: httpx.Client,
    token: str,
    method: str,
    payload: Optional[Mapping[str, Any]] = None,
) -> Mapping[str, Any]:
    try:
        response = client.post(
            f"https://api.telegram.org/bot{token}/{method}",
            json=payload,
        )
    except httpx.HTTPError as exc:
        raise WebhookRegistrationError(f"Telegram {method} request failed.") from exc

    try:
        body = response.json()
    except ValueError as exc:
        raise _telegram_error(response, method) from exc

    if response.status_code >= 400 or not isinstance(body, dict) or body.get("ok") is not True:
        raise _telegram_error(response, method)
    return body


def register_webhook(
    token: str,
    service_url: str,
    secret: str,
    *,
    client: Optional[httpx.Client] = None,
) -> WebhookStatus:
    """Set the webhook and return the status reported by Telegram."""

    token = _required_value("BOT_TOKEN", token)
    secret = _required_value("TELEGRAM_WEBHOOK_SECRET", secret)
    webhook_url = _service_webhook_url(service_url)
    payload = {
        "url": webhook_url,
        "secret_token": secret,
        "allowed_updates": ALLOWED_UPDATES,
        "drop_pending_updates": True,
    }

    owned_client = client is None
    client = client or httpx.Client(timeout=20.0)
    try:
        _call_telegram(client, token, "setWebhook", payload)
        info = _call_telegram(client, token, "getWebhookInfo")
    finally:
        if owned_client:
            client.close()

    result = info.get("result")
    if not isinstance(result, dict):
        raise WebhookRegistrationError("Telegram getWebhookInfo returned an invalid response.")

    pending = result.get("pending_update_count", 0)
    if not isinstance(pending, int) or pending < 0:
        raise WebhookRegistrationError(
            "Telegram getWebhookInfo returned an invalid pending update count."
        )

    return WebhookStatus(
        url=str(result.get("url", "")),
        pending_update_count=pending,
        last_error_message=(
            str(result["last_error_message"])
            if result.get("last_error_message")
            else None
        ),
    )


def register_from_environment(
    *,
    service_url: Optional[str] = None,
    client: Optional[httpx.Client] = None,
) -> WebhookStatus:
    """Register using environment configuration used by deployment tooling."""

    configured_url = (
        service_url
        or os.getenv("SERVICE_URL")
        or os.getenv("RENDER_EXTERNAL_URL")
        or os.getenv("VERCEL_URL")
    )
    if configured_url and not urlparse(configured_url).scheme:
        configured_url = f"https://{configured_url}"
    return register_webhook(
        os.getenv("BOT_TOKEN"),
        configured_url,
        os.getenv("TELEGRAM_WEBHOOK_SECRET"),
        client=client,
    )
