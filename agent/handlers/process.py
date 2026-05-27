"""/ps /kill /killname /start /svc"""
from __future__ import annotations
import re
import subprocess
import psutil
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..auth import admin_only
from ..router import need_target
from ..utils import code_block, human_bytes


@admin_only
@need_target
async def ps_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    pattern = args[0] if args else None
    rx = re.compile(pattern, re.I) if pattern else None
    rows = []
    for p in psutil.process_iter(["pid", "name", "username", "memory_info"]):
        try:
            n = p.info["name"] or ""
            if rx and not rx.search(n):
                continue
            rows.append((p.info["pid"], n, p.info["memory_info"].rss))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    rows.sort(key=lambda r: r[2], reverse=True)
    rows = rows[:40]
    body = "\n".join(f"{pid:>6}  {n:<28}  {human_bytes(rss)}" for pid, n, rss in rows)
    await update.message.reply_text(code_block(body or "(rỗng)"), parse_mode="Markdown")


@admin_only
@need_target
async def kill_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /kill <pc> <pid>")
    try:
        pid = int(args[0])
        p = psutil.Process(pid)
        name = p.name()
        p.terminate()
        try:
            p.wait(5)
        except psutil.TimeoutExpired:
            p.kill()
        await update.message.reply_text(f"✅ Đã kill {pid} ({name})")
    except psutil.NoSuchProcess:
        await update.message.reply_text("Không tìm thấy PID.")


@admin_only
@need_target
async def killname_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /killname <pc> <exe>")
    target = args[0].lower()
    killed = []
    for p in psutil.process_iter(["pid", "name"]):
        try:
            if (p.info["name"] or "").lower() == target:
                p.terminate()
                killed.append(p.info["pid"])
        except psutil.Error:
            pass
    await update.message.reply_text(f"✅ Đã đóng {len(killed)} PID của {target}: {killed}")


@admin_only
@need_target
async def start_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cfg = ctx.bot_data["config"]
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /start <pc> <alias|path>")
    target = args[0]
    path = cfg.app_aliases.get(target, target)
    try:
        subprocess.Popen(path, shell=True)
        await update.message.reply_text(f"🚀 Đã chạy: {path}")
    except Exception as e:
        await update.message.reply_text(f"❌ {e}")


@admin_only
@need_target
async def svc_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        # list services
        out = subprocess.check_output(
            ["powershell", "-Command", "Get-Service | Where-Object Status -eq Running | Select Name,DisplayName | ConvertTo-Csv -NoTypeInformation"],
            text=True, timeout=10,
        )
        await update.message.reply_text(code_block(out[:3500]), parse_mode="Markdown")
        return
    action, name = args[0], args[1] if len(args) > 1 else None
    if action not in {"start", "stop", "restart"} or not name:
        return await update.message.reply_text("Cú pháp: /svc <pc> start|stop|restart <name>")
    cmd = {"start": "Start-Service", "stop": "Stop-Service", "restart": "Restart-Service"}[action]
    out = subprocess.run(["powershell", "-Command", f"{cmd} -Name '{name}'"], capture_output=True, text=True)
    await update.message.reply_text(out.stdout + out.stderr or "ok")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("ps", ps_cmd))
    app.add_handler(CommandHandler("kill", kill_cmd))
    app.add_handler(CommandHandler("killname", killname_cmd))
    app.add_handler(CommandHandler("startapp", start_cmd))
    app.add_handler(CommandHandler("svc", svc_cmd))
