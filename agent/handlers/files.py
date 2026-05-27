"""/ls /get /put /find /rm /zip /unzip /clipboard"""
from __future__ import annotations
import os
import shutil
import zipfile
from pathlib import Path

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from ..auth import admin_only
from ..router import need_target, parse_target, for_me
from ..utils import code_block, human_bytes


@admin_only
@need_target
async def ls_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /ls <pc> <path>")
    p = Path(args[0])
    if not p.exists():
        return await update.message.reply_text("Không tồn tại.")
    items = []
    for e in list(p.iterdir())[:200]:
        try:
            sz = e.stat().st_size if e.is_file() else 0
            items.append((e.is_dir(), e.name, sz))
        except OSError:
            pass
    items.sort(key=lambda x: (not x[0], -x[2]))
    body = "\n".join(
        f"{'📁' if d else '📄'} {name}  {('' if d else human_bytes(sz))}"
        for d, name, sz in items
    )
    await update.message.reply_text(code_block(body or "(rỗng)"), parse_mode="Markdown")


@admin_only
@need_target
async def get_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /get <pc> <path>")
    p = Path(args[0])
    if not p.is_file():
        return await update.message.reply_text("Không phải file.")
    if p.stat().st_size > 50 * 1024 * 1024:
        return await update.message.reply_text("⚠️ File >50MB, dùng /zip rồi /get phần.")
    with p.open("rb") as f:
        await update.message.reply_document(document=f, filename=p.name)


async def put_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Upload file: reply một file với caption `/put <pc> <dst>`."""
    cfg = ctx.bot_data["config"]
    if update.effective_chat.id not in cfg.admin_chat_ids:
        return
    msg = update.message
    if not msg or not msg.document or not (msg.caption or "").startswith("/put"):
        return
    target, args = parse_target(msg.caption)
    if not for_me(target, cfg.pc_name) or not args:
        return
    dst = Path(args[0])
    dst.parent.mkdir(parents=True, exist_ok=True)
    file = await msg.document.get_file()
    await file.download_to_drive(custom_path=str(dst))
    await msg.reply_text(f"✅ Lưu {dst} ({human_bytes(dst.stat().st_size)})")


@admin_only
@need_target
async def find_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if len(args) < 2:
        return await update.message.reply_text("Cú pháp: /find <pc> <root> <pattern>")
    root, pattern = Path(args[0]), args[1]
    hits = list(root.rglob(pattern))[:50]
    body = "\n".join(str(h) for h in hits) or "(không thấy)"
    await update.message.reply_text(code_block(body[:3500]), parse_mode="Markdown")


@admin_only
@need_target
async def rm_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /rm <pc> <path>")
    p = Path(args[0])
    if not p.exists():
        return await update.message.reply_text("Không tồn tại.")
    if p.is_dir():
        shutil.rmtree(p)
    else:
        p.unlink()
    await update.message.reply_text(f"🗑️ Đã xoá {p}")


@admin_only
@need_target
async def zip_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if len(args) < 2:
        return await update.message.reply_text("Cú pháp: /zip <pc> <src> <dst.zip>")
    src, dst = Path(args[0]), Path(args[1])
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zf:
        if src.is_dir():
            for f in src.rglob("*"):
                if f.is_file():
                    zf.write(f, f.relative_to(src))
        else:
            zf.write(src, src.name)
    await update.message.reply_text(f"📦 {dst} ({human_bytes(dst.stat().st_size)})")


@admin_only
@need_target
async def unzip_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if len(args) < 2:
        return await update.message.reply_text("Cú pháp: /unzip <pc> <src.zip> <dst_dir>")
    src, dst = Path(args[0]), Path(args[1])
    dst.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(src, "r") as zf:
        zf.extractall(dst)
    await update.message.reply_text(f"📂 Đã giải vào {dst}")


@admin_only
@need_target
async def clipboard_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        import pyperclip
    except ImportError:
        return await update.message.reply_text("Chưa cài pyperclip.")
    txt = pyperclip.paste() or "(rỗng)"
    await update.message.reply_text(code_block(txt[:3500]), parse_mode="Markdown")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("ls", ls_cmd))
    app.add_handler(CommandHandler("get", get_cmd))
    app.add_handler(CommandHandler("find", find_cmd))
    app.add_handler(CommandHandler("rm", rm_cmd))
    app.add_handler(CommandHandler("zip", zip_cmd))
    app.add_handler(CommandHandler("unzip", unzip_cmd))
    app.add_handler(CommandHandler("clipboard", clipboard_cmd))
    app.add_handler(MessageHandler(filters.Document.ALL & filters.CaptionRegex(r"^/put\b"), put_handler))
