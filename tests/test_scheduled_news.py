"""Tests for the per-user scheduled broadcast contract."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import NewsBot.telegram_bot as telegram_bot


def test_scheduled_broadcast_isolates_user_failures_and_counts_results(monkeypatch):
    bot = telegram_bot.TelegramBot.__new__(telegram_bot.TelegramBot)
    users = [
        SimpleNamespace(chat_id="en-user"),
        SimpleNamespace(chat_id="fa-user"),
        SimpleNamespace(chat_id="failed-user"),
    ]
    monkeypatch.setattr(telegram_bot, "get_all_users", lambda: users)

    delivered = []

    async def send_news(chat_id):
        delivered.append(chat_id)
        if chat_id == "failed-user":
            return False
        return True

    bot.send_news_to_user = send_news
    summary = asyncio.run(bot.send_scheduled_news())

    assert delivered == ["en-user", "fa-user", "failed-user"]
    assert summary == {"users": 3, "sent": 2, "failed": 1}


def test_scheduled_broadcast_preserves_english_and_farsi_delivery(monkeypatch):
    messages = []

    class FakeSender:
        async def send_message(self, chat_id, text, **kwargs):
            messages.append((chat_id, text))

    bot = telegram_bot.TelegramBot.__new__(telegram_bot.TelegramBot)
    bot.app = SimpleNamespace(bot=FakeSender())
    bot.news_fetcher = SimpleNamespace(
        fetch_news_by_topics_and_sources=lambda *args, **kwargs: []
    )
    bot._perf_log_enabled = False
    users = [SimpleNamespace(chat_id="en-user"), SimpleNamespace(chat_id="fa-user")]
    monkeypatch.setattr(telegram_bot, "get_all_users", lambda: users)
    monkeypatch.setattr(telegram_bot, "get_user", lambda chat_id: object())
    monkeypatch.setattr(telegram_bot, "get_enabled_sources_for_user", lambda chat_id: ["source"])
    monkeypatch.setattr(telegram_bot, "get_enabled_topics_for_user", lambda chat_id: ["topic"])
    monkeypatch.setattr(
        telegram_bot,
        "get_user_language",
        lambda chat_id: "fa" if chat_id == "fa-user" else "en",
    )
    bot.send_news_to_user = telegram_bot.TelegramBot.send_news_to_user.__get__(bot)

    summary = asyncio.run(bot.send_scheduled_news())

    assert summary == {"users": 2, "sent": 2, "failed": 0}
    assert messages == [
        ("en-user", "📭 No news found matching your preferences. Try adjusting your topics or sources."),
        ("fa-user", "📭 هیچ خبری مطابق با تنظیمات شما یافت نشد. موضوعات یا منابع خود را تنظیم کنید."),
    ]


def test_scheduled_broadcast_propagates_fatal_user_lookup_failure(monkeypatch):
    bot = telegram_bot.TelegramBot.__new__(telegram_bot.TelegramBot)
    monkeypatch.setattr(
        telegram_bot,
        "get_all_users",
        lambda: (_ for _ in ()).throw(RuntimeError("database unavailable")),
    )

    try:
        asyncio.run(bot.send_scheduled_news())
    except RuntimeError as exc:
        assert str(exc) == "database unavailable"
    else:
        raise AssertionError("fatal user lookup failure was swallowed")


def test_daily_workflow_uses_schedule_manual_dispatch_secrets_and_bounded_timeout():
    workflow = (
        __import__("pathlib")
        .Path(".github/workflows/daily-scheduled-news.yml")
        .read_text()
    )

    assert 'cron: "30 4 * * *"' in workflow
    assert "workflow_dispatch:" in workflow
    assert "secrets.SCHEDULED_NEWS_URL" in workflow
    assert "secrets.SCHEDULED_NEWS_SECRET" in workflow
    assert '"X-Cron-Secret: ${SCHEDULED_NEWS_SECRET}"' in workflow
    assert "--fail" in workflow
    assert "--max-time 295" in workflow
