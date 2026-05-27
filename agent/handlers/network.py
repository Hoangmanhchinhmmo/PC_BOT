"""/ip /wifi /ping /trace /ports"""
from __future__ import annotations
import socket
import subprocess

import psutil
import requests
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..auth import admin_only
from ..router import need_target
from ..utils import code_block, run_cmd


@admin_only
@need_target
async def ip_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    lan = socket.gethostbyname(socket.gethostname())
    pub = "—"
    try:
        pub = requests.get("https://api.ipify.org", timeout=5).text
    except Exception:
        pass
    rx, _ = await run_cmd("ipconfig /all", timeout=5)
    await update.message.reply_text(
        f"LAN: {lan}\nPublic: {pub}\n\n" + code_block(_[:3000]), parse_mode="Markdown"
    )


@admin_only
@need_target
async def wifi_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    _, out = await run_cmd("netsh wlan show interfaces", timeout=5)
    await update.message.reply_text(code_block(out[:3500]), parse_mode="Markdown")


@admin_only
@need_target
async def ping_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /ping <pc> <host>")
    _, out = await run_cmd(f"ping -n 4 {args[0]}", timeout=15)
    await update.message.reply_text(code_block(out[:3500]), parse_mode="Markdown")


@admin_only
@need_target
async def trace_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /trace <pc> <host>")
    _, out = await run_cmd(f"tracert -d -h 15 {args[0]}", timeout=60)
    await update.message.reply_text(code_block(out[:3500]), parse_mode="Markdown")


@admin_only
@need_target
async def ports_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    rows = []
    for c in psutil.net_connections(kind="inet"):
        if c.status == psutil.CONN_LISTEN:
            addr = f"{c.laddr.ip}:{c.laddr.port}"
            rows.append(f"{addr:<28}  pid={c.pid}")
    await update.message.reply_text(code_block("\n".join(rows[:80])), parse_mode="Markdown")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("ip", ip_cmd))
    app.add_handler(CommandHandler("wifi", wifi_cmd))
    app.add_handler(CommandHandler("ping", ping_cmd))
    app.add_handler(CommandHandler("trace", trace_cmd))
    app.add_handler(CommandHandler("ports", ports_cmd))
