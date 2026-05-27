"""B9 Scheduler: /at /cron /jobs /rmjob

- Job lưu ở ProgramData/jobs.json để sống sót khi restart agent.
- Dùng APScheduler AsyncIOScheduler (qua PTB JobQueue đã có sẵn loop).
- /at HH:MM <cmd...>      → chạy 1 lần hôm nay (hoặc mai nếu đã qua)
- /cron "<expr>" <cmd...> → cron 5-field
- Khi đến giờ, agent tự gửi text command đó vào chat admin[0] để bot tự xử lý
  (đơn giản hơn dispatch nội bộ; admin sẽ thấy lệnh được phát + kết quả).
"""
from __future__ import annotations
import json
import shlex
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
from loguru import logger
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..auth import admin_only
from ..router import need_target
from ..config import PROGRAMDATA
from ..utils import code_block

JOBS_FILE = PROGRAMDATA / "jobs.json"

_scheduler: AsyncIOScheduler | None = None
_app_ref: Application | None = None


def _load_jobs() -> list[dict]:
    if not JOBS_FILE.exists():
        return []
    try:
        return json.loads(JOBS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save_jobs(jobs: list[dict]) -> None:
    JOBS_FILE.write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8")


def _add_to_store(rec: dict) -> None:
    jobs = _load_jobs()
    jobs.append(rec)
    _save_jobs(jobs)


def _remove_from_store(job_id: str) -> bool:
    jobs = _load_jobs()
    new = [j for j in jobs if j["id"] != job_id]
    if len(new) == len(jobs):
        return False
    _save_jobs(new)
    return True


async def _fire(cmd_text: str, job_id: str, kind: str):
    """Khi đến giờ — gửi text vào chat admin[0] để bot tự xử lý lệnh."""
    assert _app_ref is not None
    cfg = _app_ref.bot_data["config"]
    try:
        await _app_ref.bot.send_message(
            chat_id=cfg.admin_chat_ids[0],
            text=f"⏰ job `{job_id}` ({kind}) → `{cmd_text}`",
            parse_mode="Markdown",
        )
        # Phát lệnh thực sự (bot không tự kích hoạt CommandHandler từ bot gửi đi —
        # chỉ kích hoạt khi user/admin gửi. Vì vậy ta dispatch nội bộ qua process_update).
        await _dispatch_local(cmd_text)
    except Exception as e:
        logger.exception(f"job fire fail: {e}")
    if kind == "once":
        _remove_from_store(job_id)


async def _dispatch_local(cmd_text: str) -> None:
    """Tạo Update giả lập để PTB chạy CommandHandler tương ứng."""
    from telegram import Update, Message, Chat, User
    assert _app_ref is not None
    cfg = _app_ref.bot_data["config"]
    chat_id = cfg.admin_chat_ids[0]
    # Build minimal Message object
    chat = Chat(id=chat_id, type="private")
    user = User(id=chat_id, first_name="scheduler", is_bot=False)
    msg = Message(
        message_id=int(time.time()),
        date=datetime.now(),
        chat=chat,
        from_user=user,
        text=cmd_text,
    )
    msg.set_bot(_app_ref.bot)
    upd = Update(update_id=int(time.time() * 1000) % 2**31, message=msg)
    await _app_ref.process_update(upd)


def _ensure_scheduler(app: Application) -> AsyncIOScheduler:
    global _scheduler, _app_ref
    _app_ref = app
    if _scheduler is None:
        _scheduler = AsyncIOScheduler(timezone="Asia/Ho_Chi_Minh")
        _scheduler.start()
    return _scheduler


def _restore_jobs() -> None:
    """Re-register tất cả job từ jobs.json khi agent start."""
    assert _scheduler is not None
    for rec in _load_jobs():
        try:
            _register_job_from_record(rec)
        except Exception as e:
            logger.warning(f"restore job fail {rec.get('id')}: {e}")


def _register_job_from_record(rec: dict) -> None:
    assert _scheduler is not None
    job_id = rec["id"]
    kind = rec["kind"]
    cmd = rec["cmd"]
    if kind == "once":
        when = datetime.fromisoformat(rec["when"])
        if when < datetime.now():
            return  # đã qua
        trigger = DateTrigger(run_date=when)
    else:
        trigger = CronTrigger.from_crontab(rec["expr"], timezone="Asia/Ho_Chi_Minh")
    _scheduler.add_job(_fire, trigger, args=[cmd, job_id, kind], id=job_id, replace_existing=True)


# ---------------- Commands ----------------

@admin_only
@need_target
async def at_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if len(args) < 2:
        return await update.message.reply_text("Cú pháp: /at <pc> HH:MM <subcmd...>")
    hm = args[0]
    try:
        hh, mm = map(int, hm.split(":"))
    except Exception:
        return await update.message.reply_text("Giờ sai (cần HH:MM).")
    now = datetime.now()
    when = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if when <= now:
        when += timedelta(days=1)
    sub = " ".join(args[1:])
    if not sub.startswith("/"):
        sub = "/" + sub
    job_id = uuid.uuid4().hex[:8]
    rec = {"id": job_id, "kind": "once", "when": when.isoformat(timespec="seconds"), "cmd": sub}
    _add_to_store(rec)
    _register_job_from_record(rec)
    await update.message.reply_text(
        f"📅 Job `{job_id}` @ {when:%Y-%m-%d %H:%M} → `{sub}`", parse_mode="Markdown"
    )


@admin_only
@need_target
async def cron_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    raw = update.message.text or ""
    # /cron <pc> "expr" <subcmd...>
    try:
        toks = shlex.split(raw, posix=False)
    except ValueError as e:
        return await update.message.reply_text(f"Lỗi parse: {e}")
    if len(toks) < 4:
        return await update.message.reply_text(
            'Cú pháp: /cron <pc> "<m h dom mon dow>" <subcmd...>'
        )
    expr = toks[2].strip('"')
    sub = " ".join(toks[3:])
    if not sub.startswith("/"):
        sub = "/" + sub
    try:
        CronTrigger.from_crontab(expr, timezone="Asia/Ho_Chi_Minh")
    except Exception as e:
        return await update.message.reply_text(f"Cron expr sai: {e}")
    job_id = uuid.uuid4().hex[:8]
    rec = {"id": job_id, "kind": "cron", "expr": expr, "cmd": sub}
    _add_to_store(rec)
    _register_job_from_record(rec)
    await update.message.reply_text(
        f"🔁 Job `{job_id}` cron `{expr}` → `{sub}`", parse_mode="Markdown"
    )


@admin_only
@need_target
async def jobs_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    jobs = _load_jobs()
    if not jobs:
        return await update.message.reply_text("(không có job)")
    lines = []
    for j in jobs:
        when = j.get("when") or j.get("expr") or "?"
        lines.append(f"{j['id']}  {j['kind']:<5}  {when}  {j['cmd']}")
    await update.message.reply_text(code_block("\n".join(lines)), parse_mode="Markdown")


@admin_only
@need_target
async def rmjob_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /rmjob <pc> <id>")
    job_id = args[0]
    assert _scheduler is not None
    try:
        _scheduler.remove_job(job_id)
    except Exception:
        pass
    ok = _remove_from_store(job_id)
    await update.message.reply_text("🗑️ Đã xoá." if ok else "Không tìm thấy job.")


def register(app: Application) -> None:
    _ensure_scheduler(app)
    _restore_jobs()
    app.add_handler(CommandHandler("at", at_cmd))
    app.add_handler(CommandHandler("cron", cron_cmd))
    app.add_handler(CommandHandler("jobs", jobs_cmd))
    app.add_handler(CommandHandler("rmjob", rmjob_cmd))
