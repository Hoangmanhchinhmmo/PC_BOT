"""Giám sát hệ thống: /info /cpu /ram /disk /uptime /battery /who"""
from __future__ import annotations
import platform
import socket
import time
import psutil
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..auth import admin_only, audit
from ..router import need_target
from ..utils import human_bytes, code_block


@admin_only
@need_target
async def info_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cfg = ctx.bot_data["config"]
    uname = platform.uname()
    boot = time.strftime("%Y-%m-%d %H:%M", time.localtime(psutil.boot_time()))
    users = ", ".join(u.name for u in psutil.users()) or "—"
    ip = socket.gethostbyname(socket.gethostname())
    cpu = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory()
    txt = (
        f"🖥️ *{cfg.pc_name}*\n"
        f"OS: {uname.system} {uname.release} ({uname.version})\n"
        f"Host: {uname.node}  IP: {ip}\n"
        f"CPU: {uname.processor} — {cpu:.0f}%\n"
        f"RAM: {human_bytes(ram.used)}/{human_bytes(ram.total)} ({ram.percent}%)\n"
        f"Boot: {boot}\n"
        f"Users: {users}\n"
        f"Agent: v{ctx.bot_data.get('version','?')}"
    )
    await update.message.reply_text(txt, parse_mode="Markdown")
    audit(update.effective_chat.id, "/info", "ok")


@admin_only
@need_target
async def cpu_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    pct = psutil.cpu_percent(interval=1.0, percpu=True)
    top = sorted(
        ((p.info["pid"], p.info["name"], p.info["cpu_percent"]) for p in psutil.process_iter(["pid", "name", "cpu_percent"])),
        key=lambda x: x[2], reverse=True,
    )[:5]
    body = "Per-core: " + ", ".join(f"{p:.0f}%" for p in pct) + "\n\nTop 5:\n"
    body += "\n".join(f"  {pid:>6}  {name:<25}  {c:>5.1f}%" for pid, name, c in top)
    await update.message.reply_text(code_block(body), parse_mode="Markdown")


@admin_only
@need_target
async def ram_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    vm = psutil.virtual_memory()
    sm = psutil.swap_memory()
    top = sorted(
        psutil.process_iter(["pid", "name", "memory_info"]),
        key=lambda p: p.info["memory_info"].rss, reverse=True,
    )[:5]
    body = (
        f"RAM: {human_bytes(vm.used)}/{human_bytes(vm.total)} ({vm.percent}%)\n"
        f"Swap: {human_bytes(sm.used)}/{human_bytes(sm.total)} ({sm.percent}%)\n\n"
        "Top 5 RAM:\n"
        + "\n".join(
            f"  {p.info['pid']:>6}  {p.info['name']:<25}  {human_bytes(p.info['memory_info'].rss)}"
            for p in top
        )
    )
    await update.message.reply_text(code_block(body), parse_mode="Markdown")


@admin_only
@need_target
async def disk_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    lines = []
    for p in psutil.disk_partitions(all=False):
        try:
            u = psutil.disk_usage(p.mountpoint)
            lines.append(f"{p.device:<6} {human_bytes(u.used):>10}/{human_bytes(u.total):>10}  {u.percent:>5}%")
        except PermissionError:
            continue
    await update.message.reply_text(code_block("\n".join(lines)), parse_mode="Markdown")


@admin_only
@need_target
async def uptime_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    seconds = time.time() - psutil.boot_time()
    d, rem = divmod(int(seconds), 86400)
    h, rem = divmod(rem, 3600)
    m, _ = divmod(rem, 60)
    await update.message.reply_text(f"⏱️ Uptime: {d}d {h}h {m}m")


@admin_only
@need_target
async def battery_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    b = psutil.sensors_battery()
    if not b:
        return await update.message.reply_text("Không có pin (desktop).")
    state = "🔌 sạc" if b.power_plugged else "🔋 dùng pin"
    left = "—" if b.secsleft in (-1, -2) else f"{b.secsleft//3600}h{(b.secsleft%3600)//60}m"
    await update.message.reply_text(f"{state} — {b.percent}% — còn lại {left}")


@admin_only
@need_target
async def who_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    users = psutil.users()
    if not users:
        return await update.message.reply_text("Không có user đang login.")
    txt = "\n".join(f"{u.name}  host={u.host}  since={time.strftime('%H:%M', time.localtime(u.started))}" for u in users)
    await update.message.reply_text(code_block(txt), parse_mode="Markdown")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("info", info_cmd))
    app.add_handler(CommandHandler("cpu", cpu_cmd))
    app.add_handler(CommandHandler("ram", ram_cmd))
    app.add_handler(CommandHandler("disk", disk_cmd))
    app.add_handler(CommandHandler("uptime", uptime_cmd))
    app.add_handler(CommandHandler("battery", battery_cmd))
    app.add_handler(CommandHandler("who", who_cmd))
