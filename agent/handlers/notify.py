"""/toast /msgbox /wallpaper"""
from __future__ import annotations
import asyncio
import ctypes
import os
from pathlib import Path

import requests
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..auth import admin_only
from ..router import need_target
from ..config import CACHE_DIR


@admin_only
@need_target
async def toast_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    raw = " ".join(args)
    if "::" in raw:
        title, body = (s.strip() for s in raw.split("::", 1))
    else:
        title, body = "PCBot", raw or "Hello"
    try:
        from win10toast_click import ToastNotifier
        ToastNotifier().show_toast(title, body, duration=8, threaded=True)
    except Exception:
        # fallback msgbox không block
        ctypes.windll.user32.MessageBoxW(0, body, title, 0x40 | 0x1000)
    await update.message.reply_text("📣 Đã gửi toast.")


@admin_only
@need_target
async def msgbox_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = " ".join(ctx.user_data.get("args", [])) or "Thông báo từ admin"

    def _show():
        return ctypes.windll.user32.MessageBoxW(0, text, "PCBot", 0x40 | 0x1000)

    await asyncio.to_thread(_show)
    await update.message.reply_text("✅ User đã đóng dialog.")


@admin_only
@need_target
async def wallpaper_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /wallpaper <pc> <file|url>")
    src = args[0]
    if src.startswith(("http://", "https://")):
        path = CACHE_DIR / "wallpaper.jpg"
        r = requests.get(src, timeout=20)
        path.write_bytes(r.content)
    else:
        path = Path(src)
    SPI_SETDESKWALLPAPER = 20
    ok = ctypes.windll.user32.SystemParametersInfoW(SPI_SETDESKWALLPAPER, 0, str(path), 3)
    await update.message.reply_text("🖼️ OK" if ok else "❌ Không đổi được wallpaper")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("toast", toast_cmd))
    app.add_handler(CommandHandler("msgbox", msgbox_cmd))
    app.add_handler(CommandHandler("wallpaper", wallpaper_cmd))
