"""/cmd /ps1 — có whitelist + flag unsafe."""
from __future__ import annotations
import shlex
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..auth import admin_only
from ..router import need_target
from ..utils import code_block, run_cmd

SAFE_PREFIXES = (
    "ipconfig", "ping", "tracert", "nslookup", "netstat",
    "whoami", "hostname", "tasklist", "systeminfo", "powercfg",
    "wmic", "dir", "where", "type ", "echo ", "set ", "chcp",
    "net session", "net user", "net localgroup", "net statistics",
)


def _is_safe(cmd: str) -> bool:
    c = cmd.strip().lower()
    return any(c.startswith(p) for p in SAFE_PREFIXES)


@admin_only
@need_target
async def cmd_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cfg = ctx.bot_data["config"]
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /cmd <pc> <lệnh>")
    cmd = " ".join(args)
    if not cfg.unsafe_shell and not _is_safe(cmd):
        return await update.message.reply_text(
            "⛔ Lệnh không nằm trong whitelist. Bật `unsafe_shell=true` trong config nếu muốn full shell."
        )
    code, out = await run_cmd(cmd, timeout=30)
    out = out[:3500] or "(no output)"
    await update.message.reply_text(f"exit={code}\n" + code_block(out), parse_mode="Markdown")


@admin_only
@need_target
async def ps1_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cfg = ctx.bot_data["config"]
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /ps1 <pc> <powershell script>")
    if not cfg.unsafe_shell:
        return await update.message.reply_text("⛔ /ps1 yêu cầu unsafe_shell=true.")
    script = " ".join(args)
    code, out = await run_cmd(f'powershell -NoProfile -Command "{script}"', timeout=30)
    await update.message.reply_text(f"exit={code}\n" + code_block((out or "(no output)")[:3500]), parse_mode="Markdown")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("cmd", cmd_handler))
    app.add_handler(CommandHandler("ps1", ps1_handler))
