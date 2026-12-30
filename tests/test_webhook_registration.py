"""Contract tests for the Telegram webhook registration command."""

from __future__ import annotations

import httpx

import scripts.register_webhook as register_command
from NewsBot.webhook_registration import (
    WebhookRegistrationError,
    register_from_environment,
)


def test_registration_sets_expected_payload_and_verifies_status(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "bot-token-value")
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "secret-value")
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path.endswith("/setWebhook"):
            return httpx.Response(200, json={"ok": True, "result": True})
        return httpx.Response(
            200,
            json={
                "ok": True,
                "result": {
                    "url": "https://example.vercel.app/webhook",
                    "pending_update_count": 3,
                },
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    status = register_from_environment(
        service_url="https://example.vercel.app/",
        client=client,
    )

    assert [request.url.path.rsplit("/", 1)[-1] for request in requests] == [
        "setWebhook",
        "getWebhookInfo",
    ]
    assert requests[0].json() == {
        "url": "https://example.vercel.app/webhook",
        "secret_token": "secret-value",
        "allowed_updates": ["message", "callback_query"],
        "drop_pending_updates": True,
    }
    assert status.url == "https://example.vercel.app/webhook"
    assert status.pending_update_count == 3
    assert status.last_error_message is None


def test_registration_accepts_vercel_hostname_and_does_not_print_secrets(monkeypatch, capsys):
    monkeypatch.setenv("BOT_TOKEN", "bot-token-value")
    monkeypatch.setenv("VERCEL_URL", "example.vercel.app")
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "secret-value")

    def handler(request):
        if request.url.path.endswith("/setWebhook"):
            return httpx.Response(200, json={"ok": True, "result": True})
        return httpx.Response(200, json={"ok": True, "result": {"pending_update_count": 0}})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    status = register_from_environment(client=client)
    print(status)
    output = capsys.readouterr().out
    assert "bot-token-value" not in output
    assert "secret-value" not in output


def test_registration_reports_telegram_failure_without_leaking_request_values(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "bot-token-value")
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "secret-value")

    def handler(request):
        return httpx.Response(200, json={"ok": False, "description": "bad secret-value"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    try:
        register_from_environment(
            service_url="https://example.vercel.app",
            client=client,
        )
    except WebhookRegistrationError as exc:
        assert "secret-value" not in str(exc)
        assert "bot-token-value" not in str(exc)
        assert "setWebhook" in str(exc)
    else:
        raise AssertionError("registration should fail")


def test_command_reports_success_and_returns_zero(monkeypatch, capsys):
    monkeypatch.setattr(
        register_command,
        "register_from_environment",
        lambda service_url: type(
            "Status",
            (),
            {
                "url": "https://example.vercel.app/webhook",
                "pending_update_count": 0,
                "last_error_message": None,
            },
        )(),
    )

    assert register_command.main(["--service-url", "https://example.vercel.app"]) == 0
    output = capsys.readouterr().out
    assert "Webhook registered and verified." in output
    assert "Pending updates: 0" in output

