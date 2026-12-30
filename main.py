"""FastAPI entrypoint for Telegram webhook delivery."""

from __future__ import annotations

import asyncio
import hmac
import json
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from telegram import Update
from dotenv import load_dotenv

from NewsBot.db import init_db
from NewsBot.telegram_bot import TelegramBot

logger = logging.getLogger(__name__)
load_dotenv()


@asynccontextmanager
async def lifespan(application: FastAPI):
    bot_token = os.getenv("BOT_TOKEN")
    news_api_key = os.getenv("API_KEY")
    if not bot_token:
        raise ValueError("BOT_TOKEN is not set in environment variables.")
    if not news_api_key:
        raise ValueError("API_KEY is not set in environment variables.")

    init_db(create_tables=False)
    bot = TelegramBot(token=bot_token, api_key=news_api_key)
    await bot.initialize()
    application.state.bot = bot
    application.state.processing_lock = asyncio.Lock()
    try:
        yield
    finally:
        await bot.shutdown()


app = FastAPI(lifespan=lifespan)


def _authorized(request: Request) -> bool:
    expected = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
    provided = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    return bool(expected) and hmac.compare_digest(provided, expected)


def _cron_authorized(request: Request) -> bool:
    expected = os.getenv("SCHEDULED_NEWS_SECRET", "")
    provided = request.headers.get("X-Cron-Secret", "")
    return bool(expected) and hmac.compare_digest(provided, expected)


@app.post("/webhook")
async def webhook(request: Request):
    if not _authorized(request):
        return JSONResponse({"detail": "Forbidden"}, status_code=403)

    try:
        payload = await request.json()
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError, TypeError):
        return JSONResponse({"detail": "Malformed JSON"}, status_code=400)

    if not isinstance(payload, dict):
        return JSONResponse({"detail": "Invalid Telegram update"}, status_code=400)
    if not isinstance(payload.get("update_id"), int) or not any(
        key in payload for key in ("message", "callback_query")
    ):
        return JSONResponse({"detail": "Invalid Telegram update"}, status_code=400)

    bot = request.app.state.bot
    try:
        update = Update.de_json(payload, bot.app.bot)
    except Exception:
        logger.warning("Rejected invalid Telegram update payload")
        return JSONResponse({"detail": "Invalid Telegram update"}, status_code=400)
    if update.update_id is None:
        return JSONResponse({"detail": "Invalid Telegram update"}, status_code=400)
    if update.message is not None:
        valid_update = (
            update.message.message_id is not None
            and update.message.chat is not None
            and update.message.date is not None
        )
    elif update.callback_query is not None:
        valid_update = (
            bool(update.callback_query.id)
            and update.callback_query.from_user is not None
        )
    else:
        valid_update = False
    if not valid_update:
        return JSONResponse({"detail": "Invalid Telegram update"}, status_code=400)

    try:
        async with request.app.state.processing_lock:
            bot._last_processing_error = None
            await bot.app.process_update(update)
            processing_error = bot._last_processing_error
    except Exception:
        logger.exception("Telegram update processing failed")
        return JSONResponse({"detail": "Update processing failed"}, status_code=500)

    if processing_error is not None:
        logger.error(
            "Telegram update handler failed: %s",
            processing_error.__class__.__name__,
        )
        return JSONResponse({"detail": "Update processing failed"}, status_code=500)

    return {"ok": True}


@app.post("/send-scheduled-news")
async def send_scheduled_news(request: Request):
    if not _cron_authorized(request):
        return JSONResponse({"detail": "Forbidden"}, status_code=403)

    try:
        async with request.app.state.processing_lock:
            summary = await request.app.state.bot.send_scheduled_news()
    except Exception:
        logger.exception("Scheduled news broadcast failed")
        return JSONResponse({"detail": "Scheduled news broadcast failed"}, status_code=500)

    return summary
