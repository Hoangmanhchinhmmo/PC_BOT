"""/webcam /micrec /tts /play /volume /mute"""
from __future__ import annotations
import asyncio
import io
import subprocess
import time
from pathlib import Path

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ..auth import admin_only
from ..router import need_target
from ..config import CACHE_DIR


@admin_only
@need_target
async def webcam_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cfg = ctx.bot_data["config"]
    if not cfg.allow_webcam:
        return await update.message.reply_text("Webcam bị disable trong config.")
    try:
        import cv2
    except ImportError:
        return await update.message.reply_text("Chưa cài opencv-python.")
    args = ctx.user_data.get("args", [])
    duration = int(args[0]) if args and args[0].isdigit() else 0
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        return await update.message.reply_text("Không mở được webcam.")
    if duration == 0:
        ok, frame = cap.read()
        cap.release()
        if not ok:
            return await update.message.reply_text("Không đọc được frame.")
        out = CACHE_DIR / f"cam_{int(time.time())}.jpg"
        cv2.imwrite(str(out), frame)
        with out.open("rb") as f:
            await update.message.reply_photo(photo=f, caption="📷 Webcam snapshot")
        out.unlink(missing_ok=True)
    else:
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        out = CACHE_DIR / f"cam_{int(time.time())}.mp4"
        vw = cv2.VideoWriter(str(out), fourcc, 15.0, (w, h))
        end = time.time() + duration
        while time.time() < end:
            ok, frame = cap.read()
            if ok:
                vw.write(frame)
        cap.release()
        vw.release()
        with out.open("rb") as f:
            await update.message.reply_video(video=f, caption=f"🎥 webcam {duration}s")
        out.unlink(missing_ok=True)


@admin_only
@need_target
async def micrec_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    cfg = ctx.bot_data["config"]
    if not cfg.allow_mic:
        return await update.message.reply_text("Mic bị disable trong config.")
    try:
        import sounddevice as sd
        import soundfile as sf
    except ImportError:
        return await update.message.reply_text("Thiếu sounddevice/soundfile.")
    args = ctx.user_data.get("args", [])
    duration = int(args[0]) if args else 5
    fs = 44100
    rec = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype="int16")
    sd.wait()
    out = CACHE_DIR / f"mic_{int(time.time())}.wav"
    sf.write(out, rec, fs)
    with out.open("rb") as f:
        await update.message.reply_audio(audio=f, caption=f"🎙️ mic {duration}s")
    out.unlink(missing_ok=True)


@admin_only
@need_target
async def tts_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    text = " ".join(args).strip()
    if not text:
        return await update.message.reply_text("Cú pháp: /tts <pc> <nội dung>")
    try:
        import pyttsx3
    except ImportError:
        return await update.message.reply_text("Chưa cài pyttsx3.")

    def _say():
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()

    await asyncio.to_thread(_say)
    await update.message.reply_text("🔊 Đã đọc.")


@admin_only
@need_target
async def volume_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.user_data.get("args", [])
    if not args or not args[0].isdigit():
        return await update.message.reply_text("Cú pháp: /volume <pc> <0-100>")
    level = max(0, min(100, int(args[0])))
    ps = (
        f"$obj = New-Object -ComObject WScript.Shell; "
        f"$wsh = New-Object -ComObject WScript.Shell; "
        # dùng nircmd nếu có, fallback PowerShell+CoreAudioApi không có sẵn
        f"(New-Object -ComObject WScript.Shell).SendKeys([char]174)*50;"
    )
    # Cách đơn giản: dùng nircmd nếu admin cài kèm
    subprocess.Popen(f"nircmd.exe setsysvolume {int(level * 655.35)}", shell=True)
    await update.message.reply_text(f"🔉 Volume = {level}% (yêu cầu nircmd.exe trong PATH)")


def register(app: Application) -> None:
    app.add_handler(CommandHandler("webcam", webcam_cmd))
    app.add_handler(CommandHandler("micrec", micrec_cmd))
    app.add_handler(CommandHandler("tts", tts_cmd))
    app.add_handler(CommandHandler("volume", volume_cmd))
