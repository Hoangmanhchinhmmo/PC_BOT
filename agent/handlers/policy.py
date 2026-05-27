"""/block /unblock /blockedlist /blockurl /unblockurl /defender /firewall

- Block app: lưu list ở ProgramData/blocklist.txt, JobQueue quét 5s/lần và kill.
- Block URL: thêm dòng vào C:\\Windows\\System32\\drivers\\etc\\hosts.
- Defender: Get-MpComputerStatus / Start-MpScan.
- Firewall: netsh advfirewall set allprofiles state on|off.
"""
from __future__ import annotations
import os
import re
import subprocess
from pathlib import Path

import psutil
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..auth import admin_only
from ..router import need_target
from ..config import PROGRAMDATA
from ..utils import code_block, run_cmd

BLOCK_FILE = PROGRAMDATA / "blocklist.txt"
HOSTS_FILE = Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32" / "drivers" / "etc" / "hosts"
HOSTS_TAG = "# PCBot-block"


def _load_block() -> set[str]:
    if not BLOCK_FILE.exists():
        return set()
    return {x.strip().lower() for x in BLOCK_FILE.read_text(encoding="utf-8").splitlines() if x.strip()}


def _save_block(items: set[str]) -> None:
    BLOCK_FILE.write_text("\n".join(sorted(items)), encoding="utf-8")


async def _enforce_block(ctx: ContextTypes.DEFAULT_TYPE):
    """JobQueue tick: kill mọi process có tên trong blocklist."""
    blocked = _load_block()
    if not blocked:
        return
    for p in psutil.process_iter(["pid", "name"]):
        try:
            if (p.info["name"] or "").lower() in blocked:
                p.kill()
        except psutil.Error:
            pass


@admin_only
@need_target
async def block_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /block <pc> <exe>")
    name = args[0].lower()
    items = _load_block()
    items.add(name)
    _save_block(items)
    await update.message.reply_text(f"⛔ Đã chặn `{name}` (auto-kill).", parse_mode="Markdown")


@admin_only
@need_target
async def unblock_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /unblock <pc> <exe>")
    name = args[0].lower()
    items = _load_block()
    items.discard(name)
    _save_block(items)
    await update.message.reply_text(f"✅ Bỏ chặn `{name}`.", parse_mode="Markdown")


@admin_only
@need_target
async def blockedlist_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    items = sorted(_load_block())
    body = "\n".join(items) or "(rỗng)"
    await update.message.reply_text(code_block(body), parse_mode="Markdown")


def _read_hosts() -> str:
    try:
        return HOSTS_FILE.read_text(encoding="utf-8")
    except Exception:
        return ""


def _write_hosts(content: str) -> bool:
    try:
        HOSTS_FILE.write_text(content, encoding="utf-8")
        return True
    except PermissionError:
        return False


@admin_only
@need_target
async def blockurl_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /blockurl <pc> <domain>")
    domain = args[0].lower().strip()
    if not re.match(r"^[a-z0-9.\-]+$", domain):
        return await update.message.reply_text("Domain không hợp lệ.")
    content = _read_hosts()
    line = f"127.0.0.1 {domain} {HOSTS_TAG}\n"
    if domain in content:
        return await update.message.reply_text(f"Đã có `{domain}` trong hosts.", parse_mode="Markdown")
    if not _write_hosts(content + ("\n" if not content.endswith("\n") else "") + line):
        return await update.message.reply_text("❌ Cần quyền admin (chạy service as SYSTEM).")
    # Flush DNS
    subprocess.Popen("ipconfig /flushdns", shell=True)
    await update.message.reply_text(f"🌐 Chặn DNS `{domain}` ✓ (flushdns).", parse_mode="Markdown")


@admin_only
@need_target
async def unblockurl_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /unblockurl <pc> <domain>")
    domain = args[0].lower().strip()
    content = _read_hosts()
    new_lines = [ln for ln in content.splitlines() if not (HOSTS_TAG in ln and domain in ln)]
    if not _write_hosts("\n".join(new_lines) + "\n"):
        return await update.message.reply_text("❌ Cần quyền admin.")
    subprocess.Popen("ipconfig /flushdns", shell=True)
    await update.message.reply_text(f"✅ Bỏ chặn `{domain}`.", parse_mode="Markdown")


@admin_only
@need_target
async def defender_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    action = (args[0] if args else "status").lower()
    if action == "status":
        ps = "Get-MpComputerStatus | Select AMServiceEnabled,AntivirusEnabled,RealTimeProtectionEnabled,QuickScanAge,FullScanAge,NISEnabled | Format-List"
    elif action == "scan":
        ps = "Start-MpScan -ScanType QuickScan; 'Quick scan started.'"
    elif action == "fullscan":
        ps = "Start-MpScan -ScanType FullScan; 'Full scan started.'"
    elif action == "update":
        ps = "Update-MpSignature; 'Signature updated.'"
    else:
        return await update.message.reply_text("Cú pháp: /defender <pc> status|scan|fullscan|update")
    code, out = await run_cmd(f'powershell -NoProfile -Command "{ps}"', timeout=60)
    await update.message.reply_text(code_block(out[:3500] or f"exit={code}"), parse_mode="Markdown")


@admin_only
@need_target
async def firewall_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    action = (args[0] if args else "status").lower()
    if action == "status":
        cmd = "netsh advfirewall show allprofiles state"
    elif action in ("on", "off"):
        cmd = f"netsh advfirewall set allprofiles state {action}"
    else:
        return await update.message.reply_text("Cú pháp: /firewall <pc> on|off|status")
    code, out = await run_cmd(cmd, timeout=10)
    await update.message.reply_text(code_block((out or "ok")[:3500]), parse_mode="Markdown")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("block", block_cmd))
    app.add_handler(CommandHandler("unblock", unblock_cmd))
    app.add_handler(CommandHandler("blockedlist", blockedlist_cmd))
    app.add_handler(CommandHandler("blockurl", blockurl_cmd))
    app.add_handler(CommandHandler("unblockurl", unblockurl_cmd))
    app.add_handler(CommandHandler("defender", defender_cmd))
    app.add_handler(CommandHandler("firewall", firewall_cmd))
    if app.job_queue:
        app.job_queue.run_repeating(_enforce_block, interval=5, first=10, name="block-enforcer")
