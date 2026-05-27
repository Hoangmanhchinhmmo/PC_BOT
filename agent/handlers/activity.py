"""/idle /windows /focus — user activity."""
from __future__ import annotations
import ctypes
from ctypes import wintypes

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..auth import admin_only
from ..router import need_target
from ..utils import code_block, windows_idle_seconds


@admin_only
@need_target
async def idle_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    s = windows_idle_seconds()
    m, sec = divmod(s, 60)
    await update.message.reply_text(f"😴 Idle: {m}m {sec}s")


def _enum_windows() -> list[tuple[int, str]]:
    user32 = ctypes.windll.user32
    EnumWindows = user32.EnumWindows
    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    GetWindowTextW = user32.GetWindowTextW
    GetWindowTextLengthW = user32.GetWindowTextLengthW
    IsWindowVisible = user32.IsWindowVisible

    titles: list[tuple[int, str]] = []

    def cb(hwnd, _lparam):
        if not IsWindowVisible(hwnd):
            return True
        n = GetWindowTextLengthW(hwnd)
        if n == 0:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        GetWindowTextW(hwnd, buf, n + 1)
        titles.append((int(hwnd), buf.value))
        return True

    EnumWindows(EnumWindowsProc(cb), 0)
    return titles


@admin_only
@need_target
async def windows_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    wins = _enum_windows()[:40]
    body = "\n".join(f"{hwnd:>10}  {title}" for hwnd, title in wins) or "(rỗng)"
    await update.message.reply_text(code_block(body[:3500]), parse_mode="Markdown")


@admin_only
@need_target
async def focus_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    await update.message.reply_text(f"🎯 PID={pid.value}  hwnd={hwnd}\nTitle: {buf.value}")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("idle", idle_cmd))
    app.add_handler(CommandHandler("windows", windows_cmd))
    app.add_handler(CommandHandler("focus", focus_cmd))
