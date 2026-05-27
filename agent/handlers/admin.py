"""/help /pcs /whoami /version /restart_agent /audit"""
from __future__ import annotations
import os
import sys
import time
from pathlib import Path

import psutil
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..auth import admin_only
from ..router import need_target
from ..config import AUDIT_LOG
from ..utils import code_block

HELP_TEXT = (
    "*PCBot — lệnh chính*\n"
    "_Cú pháp: `/cmd <pc_name|all> [args]`_\n\n"
    "🖥️ *System*: /info /cpu /ram /disk /uptime /battery /who\n"
    "⚙️ *Process*: /ps /kill /killname /startapp /svc\n"
    "🔌 *Power*: /shutdown /restart /lock /sleep /hibernate /logoff /cancel\n"
    "📸 *Capture*: /shot /burst /record\n"
    "🎙️ *Media*: /webcam /micrec /tts /volume\n"
    "📂 *Files*: /ls /get /put /find /rm /zip /unzip /clipboard\n"
    "💻 *Shell*: /cmd /ps1 *(whitelist)*\n"
    "👀 *Activity*: /idle /windows /focus\n"
    "🌐 *Network*: /ip /wifi /ping /trace /ports\n"
    "📣 *Notify*: /toast /msgbox /wallpaper\n"
    "🛡️ *Policy*: /block /unblock /blockedlist /blockurl /unblockurl /defender /firewall\n"
    "🏷️ *Multi-PC*: /group /g /rename /loglevel /find\\_pc /note /owner\n"
    "🧱 *Inventory*: /hw /sn /apps /usb /printers /monitors /winver /startup /drivers /bt\n"
    "🗓️ *Schedule*: /at /cron /jobs /rmjob\n"
    "🛠️ *Admin*: /pcs /version /audit /restart\\_agent /whoami\n"
)


async def help_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cfg = ctx.bot_data["config"]
    if update.effective_chat.id not in cfg.admin_chat_ids:
        return
    await update.message.reply_text(HELP_TEXT, parse_mode="Markdown")


async def whoami_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cfg = ctx.bot_data["config"]
    chat_id = update.effective_chat.id
    is_admin = chat_id in cfg.admin_chat_ids
    await update.message.reply_text(
        f"chat_id: `{chat_id}`\nadmin: {is_admin}\npc_name: `{cfg.pc_name}`",
        parse_mode="Markdown",
    )


@admin_only
async def pcs_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Mỗi PC tự reply tên mình → admin gom kết quả qua nhiều message."""
    cfg = ctx.bot_data["config"]
    uptime = int(time.time() - psutil.boot_time())
    h, rem = divmod(uptime, 3600)
    m, _ = divmod(rem, 60)
    await update.message.reply_text(
        f"✅ `{cfg.pc_name}` online — up {h}h{m}m — v{ctx.bot_data.get('version','?')}",
        parse_mode="Markdown",
    )


@admin_only
@need_target
async def version_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"v{ctx.bot_data.get('version','?')} — Python {sys.version.split()[0]}"
    )


@admin_only
@need_target
async def audit_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    n = int(args[0]) if args and args[0].isdigit() else 30
    if not AUDIT_LOG.exists():
        return await update.message.reply_text("(audit log rỗng)")
    lines = AUDIT_LOG.read_text(encoding="utf-8").splitlines()[-n:]
    await update.message.reply_text(code_block("\n".join(lines)[:3500]), parse_mode="Markdown")


@admin_only
@need_target
async def restart_agent_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("♻️ Đang restart agent…")
    # NSSM/Service sẽ tự bật lại
    os._exit(0)


def register(app: Application) -> None:
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("start", help_cmd))
    app.add_handler(CommandHandler("whoami", whoami_cmd))
    app.add_handler(CommandHandler("pcs", pcs_cmd))
    app.add_handler(CommandHandler("version", version_cmd))
    app.add_handler(CommandHandler("audit", audit_cmd))
    app.add_handler(CommandHandler("restart_agent", restart_agent_cmd))
