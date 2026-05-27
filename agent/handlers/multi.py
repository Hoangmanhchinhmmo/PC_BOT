"""Quản trị nhiều PC: /group /g /rename /loglevel /find_pc /note /owner

- Groups lưu ở ProgramData/groups.json {"ketoan": ["pc01","pc02"], ...}
- /g <group> <subcmd...>: nếu pc_name nằm trong group → forward thành /<subcmd> all <args>
  Cách đơn giản nhất: parse, kiểm tra membership, rồi dispatch handler tương ứng.
  Vì command dispatch của python-telegram-bot không re-route runtime, ta dùng cách:
  inject lại message.text rồi gọi application.process_update() — phức tạp.
  Thay vào đó: /g chỉ tự reply "match" và để lệnh con phải tự handle hoặc dùng /all.
  → triển khai /g bằng cách kiểm tra group + viết lại args thành "all" rồi gọi command bằng
    cách phát hành message giả qua bot. KHÔNG khả thi với long-poll thuần.
  → đơn giản hoá: /g cho biết PC có trong group → và admin tự bấm /<subcmd> all để fan-out.

  Cải tiến thực tế: ta đăng ký 1 MessageHandler bắt mọi text bắt đầu "/g <name> ..." →
  trên các PC có name trong group → biến thành CommandHandler chạy thủ công.
"""
from __future__ import annotations
import json
import os
import sys
from pathlib import Path

from loguru import logger
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from ..auth import admin_only, audit
from ..router import need_target
from ..config import PROGRAMDATA, CONFIG_PATH
from ..utils import code_block

GROUPS_FILE = PROGRAMDATA / "groups.json"
NOTES_FILE = PROGRAMDATA / "notes.json"


def _load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------- /group <name> <pc1,pc2,...> ----------
@admin_only
async def group_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Định nghĩa group. Lệnh này KHÔNG cần target — chạy trên mọi PC để sync."""
    parts = (update.message.text or "").split(maxsplit=2)
    if len(parts) < 3:
        groups = _load_json(GROUPS_FILE)
        body = "\n".join(f"{k}: {', '.join(v)}" for k, v in groups.items()) or "(chưa có group)"
        return await update.message.reply_text(code_block(body), parse_mode="Markdown")
    name = parts[1].lower()
    members = [m.strip().lower() for m in parts[2].split(",") if m.strip()]
    groups = _load_json(GROUPS_FILE)
    if not members:
        groups.pop(name, None)
        _save_json(GROUPS_FILE, groups)
        return await update.message.reply_text(f"🗑️ Xoá group `{name}`.", parse_mode="Markdown")
    groups[name] = members
    _save_json(GROUPS_FILE, groups)
    cfg = ctx.bot_data["config"]
    # Chỉ PC đầu tiên trong group reply để tránh spam
    if cfg.pc_name == members[0]:
        await update.message.reply_text(
            f"✅ Group `{name}` = {', '.join(members)}", parse_mode="Markdown"
        )


# ---------- /g <name> <subcmd> ... ----------
async def g_dispatch(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Bắt text dạng `/g <name> <subcmd> [args]` → nếu pc thuộc group thì re-dispatch."""
    cfg = ctx.bot_data["config"]
    if update.effective_chat.id not in cfg.admin_chat_ids:
        return
    text = (update.message.text or "").strip()
    if not text.startswith("/g "):
        return
    parts = text.split(maxsplit=2)
    if len(parts) < 3:
        return await update.message.reply_text("Cú pháp: /g <group> <subcmd> [args]")
    group_name = parts[1].lower()
    rest = parts[2].strip()
    groups = _load_json(GROUPS_FILE)
    if group_name not in groups:
        return  # group không tồn tại; admin sẽ thấy 1 PC reply là đủ
    if cfg.pc_name not in groups[group_name]:
        return  # không thuộc group → im lặng
    # Rewrite: "/subcmd <args>" → nhét pc_name làm target để need_target match
    if not rest.startswith("/"):
        rest = "/" + rest
    sub_parts = rest.split(maxsplit=1)
    sub_cmd = sub_parts[0]
    sub_args = sub_parts[1] if len(sub_parts) > 1 else ""
    rewritten = f"{sub_cmd} {cfg.pc_name} {sub_args}".strip()
    # PTB v21 freeze object — unfreeze để mutate text, rồi re-dispatch
    try:
        update.message._unfreeze()
        update.message.text = rewritten
    except AttributeError:
        # Fallback nếu API _unfreeze biến mất ở version khác
        object.__setattr__(update.message, "text", rewritten)
    logger.info(f"/g rewrite → {rewritten}")
    audit(update.effective_chat.id, f"/g {group_name} {sub_parts[0]}", "dispatch")
    await ctx.application.process_update(update)


# ---------- /rename <pc> <newname> ----------
@admin_only
@need_target
async def rename_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    import configparser
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /rename <pc> <newname>")
    newname = args[0].lower().strip()
    cp = configparser.ConfigParser()
    cp.read(CONFIG_PATH, encoding="utf-8")
    cp["agent"]["pc_name"] = newname
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        cp.write(f)
    await update.message.reply_text(f"✏️ Đổi tên → `{newname}`. Restart agent…", parse_mode="Markdown")
    os._exit(0)  # NSSM auto restart


# ---------- /loglevel <pc> debug|info ----------
@admin_only
@need_target
async def loglevel_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args or args[0].upper() not in {"DEBUG", "INFO", "WARNING", "ERROR"}:
        return await update.message.reply_text("Cú pháp: /loglevel <pc> debug|info|warning|error")
    lvl = args[0].upper()
    logger.remove()
    logger.add(sys.stderr, level=lvl)
    await update.message.reply_text(f"📝 Log level → {lvl}")


# ---------- /find_pc <kw> ----------
@admin_only
async def find_pc_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cfg = ctx.bot_data["config"]
    parts = (update.message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        return
    kw = parts[1].lower().strip()
    if kw in cfg.pc_name:
        await update.message.reply_text(f"🔎 match: `{cfg.pc_name}`", parse_mode="Markdown")


# ---------- /note <pc> <text> ----------
@admin_only
@need_target
async def note_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cfg = ctx.bot_data["config"]
    args = ctx.user_data.get("args", [])
    notes = _load_json(NOTES_FILE)
    if not args:
        n = notes.get(cfg.pc_name, "(chưa có note)")
        return await update.message.reply_text(f"📝 {cfg.pc_name}: {n}")
    notes[cfg.pc_name] = " ".join(args)
    _save_json(NOTES_FILE, notes)
    await update.message.reply_text("✅ Đã lưu note.")


# ---------- /owner <pc> ----------
@admin_only
@need_target
async def owner_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    import getpass
    import psutil
    users = psutil.users()
    primary = users[0].name if users else getpass.getuser()
    await update.message.reply_text(f"👤 user_login = `{primary}`", parse_mode="Markdown")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("group", group_cmd))
    app.add_handler(CommandHandler("rename", rename_cmd))
    app.add_handler(CommandHandler("loglevel", loglevel_cmd))
    app.add_handler(CommandHandler("find_pc", find_pc_cmd))
    app.add_handler(CommandHandler("note", note_cmd))
    app.add_handler(CommandHandler("owner", owner_cmd))
    # /g <group> <subcmd> ... — không phải CommandHandler thuần vì cần rewrite
    app.add_handler(MessageHandler(filters.Regex(r"^/g\s+\S+"), g_dispatch))
