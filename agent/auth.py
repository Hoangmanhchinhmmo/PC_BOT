"""Whitelist admin + audit log + rate limit."""
from __future__ import annotations
import time
from collections import deque
from functools import wraps
from loguru import logger
from telegram import Update
from telegram.ext import ContextTypes

from .config import AUDIT_LOG

_rate_buckets: dict[int, deque[float]] = {}


def _allowed(chat_id: int, admins: list[int]) -> bool:
    return chat_id in admins


def _rate_ok(chat_id: int, limit_per_min: int) -> bool:
    now = time.time()
    bucket = _rate_buckets.setdefault(chat_id, deque())
    while bucket and now - bucket[0] > 60:
        bucket.popleft()
    if len(bucket) >= limit_per_min:
        return False
    bucket.append(now)
    return True


def audit(chat_id: int, cmd: str, result: str = "ok") -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{chat_id}\t{cmd}\t{result}\n"
    try:
        with AUDIT_LOG.open("a", encoding="utf-8") as f:
            f.write(line)
    except Exception as e:  # pragma: no cover
        logger.warning(f"Audit write fail: {e}")


def admin_only(handler):
    """Decorator: chặn nếu chat_id không trong whitelist + rate limit."""
    @wraps(handler)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        cfg = context.bot_data["config"]
        chat_id = update.effective_chat.id
        if not _allowed(chat_id, cfg.admin_chat_ids):
            logger.warning(f"Reject non-admin chat_id={chat_id}")
            audit(chat_id, update.message.text if update.message else "?", "denied")
            return
        if not _rate_ok(chat_id, cfg.rate_limit_per_min):
            await update.message.reply_text("⚠️ Rate limit, thử lại sau.")
            return
        try:
            return await handler(update, context)
        except Exception as e:
            logger.exception("Handler error")
            audit(chat_id, update.message.text or "?", f"error:{e}")
            await update.message.reply_text(f"❌ Lỗi: {e}")
    return wrapper
