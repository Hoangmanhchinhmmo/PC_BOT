"""/shutdown /restart /lock /sleep /hibernate /logoff /cancel + xác nhận 2 bước."""
from __future__ import annotations
import subprocess
import time
import uuid
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

from ..auth import admin_only
from ..router import need_target

PENDING: dict[str, tuple[str, float]] = {}  # token -> (cmd, expires_at)


def _make_confirm(cmd: str) -> InlineKeyboardMarkup:
    tok = uuid.uuid4().hex[:10]
    PENDING[tok] = (cmd, time.time() + 30)
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Xác nhận", callback_data=f"pw:{tok}:y"),
        InlineKeyboardButton("❌ Huỷ",    callback_data=f"pw:{tok}:n"),
    ]])


async def _confirm_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    _, tok, choice = q.data.split(":")
    item = PENDING.pop(tok, None)
    if not item or item[1] < time.time():
        return await q.edit_message_text("⏰ Hết hạn xác nhận.")
    if choice != "y":
        return await q.edit_message_text("❌ Đã huỷ.")
    cmd = item[0]
    subprocess.Popen(cmd, shell=True)
    await q.edit_message_text(f"⚙️ Đã thực thi: `{cmd}`", parse_mode="Markdown")


@admin_only
@need_target
async def shutdown_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    delay = int(args[0]) if args and args[0].isdigit() else 30
    cmd = f'shutdown /s /t {delay} /c "PC sẽ tắt trong {delay}s (PCBot)"'
    await update.message.reply_text(f"Tắt máy sau {delay}s — xác nhận?", reply_markup=_make_confirm(cmd))


@admin_only
@need_target
async def restart_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    delay = int(args[0]) if args and args[0].isdigit() else 30
    cmd = f'shutdown /r /t {delay} /c "Khởi động lại trong {delay}s (PCBot)"'
    await update.message.reply_text(f"Restart sau {delay}s — xác nhận?", reply_markup=_make_confirm(cmd))


@admin_only
@need_target
async def lock_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    subprocess.Popen("rundll32.exe user32.dll,LockWorkStation", shell=True)
    await update.message.reply_text("🔒 Đã khoá.")


@admin_only
@need_target
async def sleep_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    subprocess.Popen("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", shell=True)
    await update.message.reply_text("💤 Đang ngủ…")


@admin_only
@need_target
async def hibernate_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    subprocess.Popen("shutdown /h", shell=True)
    await update.message.reply_text("🛌 Hibernate…")


@admin_only
@need_target
async def logoff_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cmd = "shutdown /l"
    await update.message.reply_text("Đăng xuất user — xác nhận?", reply_markup=_make_confirm(cmd))


@admin_only
@need_target
async def cancel_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    subprocess.Popen("shutdown /a", shell=True)
    await update.message.reply_text("🛑 Đã huỷ shutdown.")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("shutdown", shutdown_cmd))
    app.add_handler(CommandHandler("restart", restart_cmd))
    app.add_handler(CommandHandler("lock", lock_cmd))
    app.add_handler(CommandHandler("sleep", sleep_cmd))
    app.add_handler(CommandHandler("hibernate", hibernate_cmd))
    app.add_handler(CommandHandler("logoff", logoff_cmd))
    app.add_handler(CommandHandler("cancel", cancel_cmd))
    app.add_handler(CallbackQueryHandler(_confirm_cb, pattern=r"^pw:"))
