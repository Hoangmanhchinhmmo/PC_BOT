"""Helpers chung."""
from __future__ import annotations
import asyncio
import ctypes
import io
import os
from pathlib import Path
from typing import Iterable


def human_bytes(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:,.1f} {unit}"
        n /= 1024
    return f"{n:,.1f} PB"


def chunk_file(path: Path, chunk_mb: int = 45) -> Iterable[Path]:
    """Telegram bot limit ~50MB / file. Chia nhỏ nếu cần."""
    size = path.stat().st_size
    limit = chunk_mb * 1024 * 1024
    if size <= limit:
        yield path
        return
    idx = 0
    with path.open("rb") as f:
        while True:
            data = f.read(limit)
            if not data:
                break
            out = path.with_suffix(path.suffix + f".part{idx:03d}")
            out.write_bytes(data)
            yield out
            idx += 1


async def run_cmd(cmd: str, timeout: int = 30, shell: bool = True) -> tuple[int, str]:
    proc = await asyncio.create_subprocess_shell(
        cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        return 124, "(timeout)"
    return proc.returncode or 0, out.decode("utf-8", errors="replace")


def windows_idle_seconds() -> int:
    """Trả về thời gian (giây) user không thao tác bàn phím/chuột."""
    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
        return 0
    tick = ctypes.windll.kernel32.GetTickCount()
    return (tick - lii.dwTime) // 1000


def md_escape(text: str) -> str:
    """Escape cho parse_mode='MarkdownV2'."""
    chars = r"_*[]()~`>#+-=|{}.!\\"
    return "".join("\\" + c if c in chars else c for c in text)


def code_block(text: str, lang: str = "") -> str:
    return f"```{lang}\n{text}\n```"
