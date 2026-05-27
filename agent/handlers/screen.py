"""/shot /shotwin /burst /record /live"""
from __future__ import annotations
import asyncio
import io
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import mss
from PIL import Image
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..auth import admin_only
from ..router import need_target
from ..config import CACHE_DIR


def _grab(monitor: int = 1, region: tuple[int, int, int, int] | None = None) -> bytes:
    with mss.mss() as sct:
        if region:
            x, y, w, h = region
            shot = sct.grab({"left": x, "top": y, "width": w, "height": h})
        else:
            shot = sct.grab(sct.monitors[monitor])
        img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        return buf.getvalue()


def _grab_all() -> bytes:
    with mss.mss() as sct:
        shot = sct.grab(sct.monitors[0])  # 0 = all combined
        img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85, optimize=True)
        return buf.getvalue()


@admin_only
@need_target
async def shot_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    monitor = 1
    region = None
    if "-all" in args:
        data = _grab_all()
    else:
        if "-m" in args:
            i = args.index("-m")
            monitor = int(args[i + 1])
        if "-region" in args:
            i = args.index("-region")
            parts = args[i + 1].split(",")
            region = tuple(int(x) for x in parts)  # type: ignore
        data = _grab(monitor=monitor, region=region)
    await update.message.reply_photo(photo=data, caption=f"🖼️ {time.strftime('%H:%M:%S')}")


@admin_only
@need_target
async def burst_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    n = int(args[0]) if args else 5
    interval = float(args[1]) if len(args) > 1 else 1.0
    for i in range(min(n, 20)):
        data = _grab()
        await update.message.reply_photo(photo=data, caption=f"#{i+1}/{n}")
        await asyncio.sleep(interval)


@admin_only
@need_target
async def record_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args:
        return await update.message.reply_text("Cú pháp: /record <pc> <duration_sec> [-fps 15] [-crf 28]")
    duration = int(args[0])
    fps = 15
    crf = 28
    if "-fps" in args:
        fps = int(args[args.index("-fps") + 1])
    if "-crf" in args:
        crf = int(args[args.index("-crf") + 1])

    if not shutil.which("ffmpeg"):
        return await update.message.reply_text("❌ Chưa cài ffmpeg.")

    out = CACHE_DIR / f"rec_{int(time.time())}.mp4"
    cmd = [
        "ffmpeg", "-y",
        "-f", "gdigrab", "-framerate", str(fps), "-i", "desktop",
        "-t", str(duration),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
        "-pix_fmt", "yuv420p",
        str(out),
    ]
    msg = await update.message.reply_text(f"⏺️ Đang quay {duration}s…")
    proc = await asyncio.create_subprocess_exec(*cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await proc.wait()
    await msg.edit_text("📤 Đang upload…")
    with out.open("rb") as f:
        await update.message.reply_video(video=f, caption=f"🎥 {duration}s @ {fps}fps")
    out.unlink(missing_ok=True)


def register(app: Application) -> None:
    app.add_handler(CommandHandler("shot", shot_cmd))
    app.add_handler(CommandHandler("burst", burst_cmd))
    app.add_handler(CommandHandler("record", record_cmd))
