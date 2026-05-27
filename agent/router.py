"""Định tuyến lệnh: lệnh phải chỉ định tên PC (hoặc 'all')."""
from __future__ import annotations
from typing import Callable, Awaitable
from telegram import Update
from telegram.ext import ContextTypes


def parse_target(text: str) -> tuple[str | None, list[str]]:
    """
    `/cmd pc01 a b c` → ('pc01', ['a','b','c'])
    `/cmd all ...`    → ('all', [...])
    Trả về (None, args) nếu không chỉ định.
    """
    parts = text.strip().split()
    if len(parts) < 2:
        return None, []
    target = parts[1].lower()
    return target, parts[2:]


def for_me(target: str | None, my_name: str) -> bool:
    if target is None:
        return False
    return target == my_name or target == "all"


def need_target(handler: Callable[..., Awaitable[None]]):
    """Decorator: chỉ chạy nếu lệnh có target khớp PC này."""
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        cfg = context.bot_data["config"]
        target, args = parse_target(update.message.text or "")
        if not for_me(target, cfg.pc_name):
            return  # im lặng — PC khác sẽ xử lý
        context.user_data["args"] = args
        return await handler(update, context)
    return wrapper
