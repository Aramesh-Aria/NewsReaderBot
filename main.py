"""FastAPI entrypoint for Telegram webhook delivery."""

from __future__ import annotations

import asyncio
import hmac
import json
import logging
import os
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from telegram import Update
from dotenv import load_dotenv

from NewsBot.db import get_engine, init_db  # init_db retained for older integrations
from NewsBot.telegram_bot import TelegramBot

logger = logging.getLogger(__name__)
load_dotenv()


@asynccontextmanager
async def lifespan(application: FastAPI):
    required = (
        "BOT_TOKEN",
        "API_KEY",
        "DATABASE_URL",
        "TELEGRAM_WEBHOOK_SECRET",
        "SCHEDULED_NEWS_SECRET",
    )
    missing = [name for name in required if not os.getenv(name, "").strip()]
    if missing:
        raise RuntimeError(
            "Missing required environment variable(s): " + ", ".join(missing)
        )
    webhook_secret = os.environ["TELEGRAM_WEBHOOK_SECRET"]
    if not 1 <= len(webhook_secret) <= 256 or not re.fullmatch(
        r"[A-Za-z0-9_-]+", webhook_secret
    ):
        raise RuntimeError(
            "TELEGRAM_WEBHOOK_SECRET must be 1-256 characters using only "
            "letters, numbers, underscores, or hyphens."
        )

    bot_token = os.environ["BOT_TOKEN"]
    news_api_key = os.environ["API_KEY"]

    # Schema changes are applied out-of-band with Alembic; startup only opens
    # the module-scoped SQLAlchemy engine.
    get_engine()
    bot = TelegramBot(token=bot_token, api_key=news_api_key)
    await bot.initialize()
    application.state.bot = bot
    application.state.processing_lock = asyncio.Lock()
    try:
        yield
    finally:
        await bot.shutdown()


app = FastAPI(lifespan=lifespan)


@app.get("/health")
async def health():
    """Return a lightweight liveness response for the hosting platform."""
    return {"ok": True}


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
