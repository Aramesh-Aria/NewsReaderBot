"""HTTP-boundary tests for the Telegram webhook service."""

from __future__ import annotations

import main


class FakeApplication:
    def __init__(self):
        self.bot = object()
        self.processed = []
        self.running = False

    async def process_update(self, update):
        self.processed.append(update)
        if update.get("fail"):
            raise RuntimeError("stub processing failure")


class FakeUpdate(dict):
    def __init__(self, payload):
        super().__init__(payload)
        self.update_id = payload.get("update_id")
        self.message = type("Message", (), {})() if "message" in payload else None
        if self.message is not None:
            self.message.message_id = payload["message"].get("message_id")
            self.message.chat = payload["message"].get("chat")
            self.message.date = payload["message"].get("date")
        self.callback_query = None


class FakeTelegramBot:
    instances = []

    def __init__(self, token, api_key):
        self.app = FakeApplication()
        self.__class__.instances.append(self)

    async def initialize(self):
        self.app.running = True

    async def shutdown(self):
        self.app.running = False

    async def send_scheduled_news(self):
        return {"users": 2, "sent": 2, "failed": 0}


def _client(monkeypatch, secret="test-secret"):
    from fastapi.testclient import TestClient

    FakeTelegramBot.instances.clear()
    monkeypatch.setenv("BOT_TOKEN", "token")
    monkeypatch.setenv("API_KEY", "api-key")
    monkeypatch.setenv("DATABASE_URL", "postgresql://unused")
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", secret)
    monkeypatch.setenv("SCHEDULED_NEWS_SECRET", "cron-secret")
    monkeypatch.setattr(main, "TelegramBot", FakeTelegramBot)
    monkeypatch.setattr(main, "init_db", lambda create_tables=False: None)
    monkeypatch.setattr(
        main.Update, "de_json", staticmethod(lambda payload, bot: FakeUpdate(payload))
    )
    return TestClient(main.app)


def _headers(secret="test-secret"):
    return {"X-Telegram-Bot-Api-Secret-Token": secret}


def _cron_headers(secret="cron-secret"):
    return {"X-Cron-Secret": secret}


def test_health_endpoint_is_available_without_authentication(monkeypatch):
    with _client(monkeypatch) as client:
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"ok": True}


def test_webhook_rejects_missing_or_wrong_secret_without_processing(monkeypatch):
    with _client(monkeypatch) as client:
        payload = {
            "update_id": 1,
            "message": {"message_id": 1, "date": 1, "chat": {"id": 1}},
        }

        assert client.post("/webhook", json=payload).status_code == 403
        assert client.post("/webhook", json=payload, headers=_headers("wrong")).status_code == 403
        assert FakeTelegramBot.instances[0].app.processed == []


def test_webhook_rejects_malformed_and_invalid_payloads(monkeypatch):
    with _client(monkeypatch) as client:
        assert client.post("/webhook", content=b"{").status_code == 403
        assert client.post(
            "/webhook", content=b"{", headers=_headers()
        ).status_code == 400
        assert client.post(
            "/webhook", json={"update_id": "not-an-int"}, headers=_headers()
        ).status_code == 400


def test_webhook_reuses_application_and_waits_for_processing(monkeypatch):
    with _client(monkeypatch) as client:
        payload = {
            "update_id": 1,
            "message": {
                "message_id": 1,
                "date": 1,
                "chat": {"id": 1},
                "text": "/start",
            },
        }

        first = client.post("/webhook", json=payload, headers=_headers())
        second = client.post(
            "/webhook",
            json={
                "update_id": 2,
                "message": {
                    "message_id": 2,
                    "date": 1,
                    "chat": {"id": 1},
                    "text": "/help",
                },
            },
            headers=_headers(),
        )

        assert first.status_code == 200
        assert second.status_code == 200
        assert len(FakeTelegramBot.instances) == 1
        assert FakeTelegramBot.instances[0].app.processed == [
            payload,
            {
                "update_id": 2,
                "message": {
                    "message_id": 2,
                    "date": 1,
                    "chat": {"id": 1},
                    "text": "/help",
                },
            },
        ]


def test_webhook_returns_500_when_processing_fails(monkeypatch):
    with _client(monkeypatch) as client:
        response = client.post(
            "/webhook",
            json={
                "update_id": 1,
                "message": {"message_id": 1, "date": 1, "chat": {"id": 1}},
                "fail": True,
            },
            headers=_headers(),
        )

        assert response.status_code == 500
        assert response.json() == {"detail": "Update processing failed"}


def test_scheduled_news_rejects_missing_or_wrong_secret(monkeypatch):
    with _client(monkeypatch) as client:
        assert client.post("/send-scheduled-news").status_code == 403
        monkeypatch.setenv("SCHEDULED_NEWS_SECRET", "cron-secret")
        assert client.post(
            "/send-scheduled-news", headers=_cron_headers("wrong")
        ).status_code == 403


def test_scheduled_news_returns_broadcast_summary(monkeypatch):
    with _client(monkeypatch) as client:
        monkeypatch.setenv("SCHEDULED_NEWS_SECRET", "cron-secret")
        response = client.post("/send-scheduled-news", headers=_cron_headers())

        assert response.status_code == 200
        assert response.json() == {"users": 2, "sent": 2, "failed": 0}


def test_scheduled_news_returns_500_for_fatal_broadcast_failure(monkeypatch):
    with _client(monkeypatch) as client:
        monkeypatch.setenv("SCHEDULED_NEWS_SECRET", "cron-secret")

        async def fail_broadcast():
            raise RuntimeError("database unavailable")

        FakeTelegramBot.instances[0].send_scheduled_news = fail_broadcast
        response = client.post("/send-scheduled-news", headers=_cron_headers())

        assert response.status_code == 500
        assert response.json() == {"detail": "Scheduled news broadcast failed"}
