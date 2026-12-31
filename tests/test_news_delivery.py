"""Regression tests for stateless pagination and uncached translation."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

from NewsBot import telegram_bot
from NewsBot.telegram_bot import TelegramBot


class FakeTranslationResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return [["translated", ""]]


class FakeTranslationClient:
    def __init__(self):
        self.calls = []

    async def get(self, url, params):
        self.calls.append((url, params))
        return FakeTranslationResponse()


class FakeCallbackQuery:
    def __init__(self, data="news:page:1"):
        self.data = data
        self.message = SimpleNamespace(chat=SimpleNamespace(id=42), message_id=7)
        self.answers = []
        self.edits = []

    async def answer(self, text=None, show_alert=False):
        self.answers.append((text, show_alert))

    async def edit_message_text(self, **kwargs):
        self.edits.append(kwargs)


def test_pagination_callback_refetches_requested_page_without_process_state(monkeypatch):
    bot = object.__new__(TelegramBot)
    bot._news_items_per_page = 2
    bot._news_fetch_max_articles = 50
    bot.news_fetcher = SimpleNamespace(
        fetch_news_by_topics_and_sources=lambda topics, sources, max_articles: [
            {"title": "One", "description": "First", "url": "https://example.com/1", "source": {"name": "A"}},
            {"title": "Two", "description": "Second", "url": "https://example.com/2", "source": {"name": "A"}},
            {"title": "Three", "description": "Third", "url": "https://example.com/3", "source": {"name": "A"}},
        ]
    )
    query = FakeCallbackQuery()
    update = SimpleNamespace(
        callback_query=query,
        effective_user=SimpleNamespace(username="reader", first_name="Reader", last_name=None),
    )

    monkeypatch.setattr(telegram_bot, "update_user_activity", lambda chat_id: None)
    monkeypatch.setattr(telegram_bot, "get_user", lambda chat_id: object())
    monkeypatch.setattr(telegram_bot, "get_user_language", lambda chat_id: "fa")
    monkeypatch.setattr(telegram_bot, "get_enabled_sources_for_user", lambda chat_id: ["source"])
    monkeypatch.setattr(telegram_bot, "get_enabled_topics_for_user", lambda chat_id: ["topic"])
    bot._translate_many = lambda texts, target_lang: asyncio.sleep(0, result={})

    asyncio.run(bot.button_click(update, None))

    assert query.answers == [(None, False)]
    assert "صفحه 2 از 2" in query.edits[0]["text"]
    callbacks = [
        button["callback_data"]
        for row in query.edits[0]["reply_markup"].to_dict()["inline_keyboard"]
        for button in row
    ]
    assert callbacks == ["news:page:0", "news:page:1"]
    assert not hasattr(bot, "_news_pagination_cache")


def test_farsi_translation_is_requested_again_on_a_later_request():
    bot = object.__new__(TelegramBot)
    bot._translate_concurrency = 8
    bot._translate_timeout_seconds = 4
    bot._translate_semaphore = asyncio.Semaphore(8)
    client = FakeTranslationClient()
    bot._get_http_client = lambda: client

    async def translate_twice():
        first = await bot._translate_many(["same title"], "fa")
        second = await bot._translate_many(["same title"], "fa")
        return first, second

    first, second = asyncio.run(translate_twice())

    assert first == {"same title": "translated"}
    assert second == {"same title": "translated"}
    assert len(client.calls) == 2
    assert not hasattr(bot, "_translation_cache")
