"""Cấu hình & secrets cho agent."""
from __future__ import annotations
import configparser
import os
import socket
import uuid
from dataclasses import dataclass, field
from pathlib import Path

PROGRAMDATA = Path(os.environ.get("PROGRAMDATA", "C:/ProgramData")) / "PCBot"
CONFIG_PATH = PROGRAMDATA / "config.ini"
LOG_DIR = PROGRAMDATA / "logs"
CACHE_DIR = PROGRAMDATA / "cache"
AUDIT_LOG = PROGRAMDATA / "audit.log"

for p in (PROGRAMDATA, LOG_DIR, CACHE_DIR):
    p.mkdir(parents=True, exist_ok=True)


@dataclass
class Config:
    bot_token: str
    admin_chat_ids: list[int]
    pc_name: str
    monitor_channel_id: int | None = None
    heartbeat_seconds: int = 300
    rate_limit_per_min: int = 30
    unsafe_shell: bool = False
    allow_webcam: bool = True
    allow_mic: bool = True
    show_tray_icon: bool = True
    notify_user_on_capture: bool = True
    machine_id: str = field(default_factory=lambda: _machine_id())
    app_aliases: dict[str, str] = field(default_factory=dict)


def _machine_id() -> str:
    # Stable per-machine identifier (MAC-based UUID).
    return str(uuid.UUID(int=uuid.getnode())).upper()


def _default_pc_name() -> str:
    return socket.gethostname().lower()


def load() -> Config:
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"Không tìm thấy {CONFIG_PATH}. Chạy installer hoặc tạo thủ công."
        )
    cp = configparser.ConfigParser()
    cp.read(CONFIG_PATH, encoding="utf-8")

    s = cp["agent"]
    admins = [int(x.strip()) for x in s.get("admin_chat_ids", "").split(",") if x.strip()]
    aliases = {}
    if cp.has_section("aliases"):
        aliases = {k: v for k, v in cp.items("aliases")}

    cfg = Config(
        bot_token=s["bot_token"].strip(),
        admin_chat_ids=admins,
        pc_name=s.get("pc_name", _default_pc_name()).strip().lower(),
        monitor_channel_id=int(s["monitor_channel_id"]) if s.get("monitor_channel_id") else None,
        heartbeat_seconds=int(s.get("heartbeat_seconds", "300")),
        rate_limit_per_min=int(s.get("rate_limit_per_min", "30")),
        unsafe_shell=s.getboolean("unsafe_shell", fallback=False),
        allow_webcam=s.getboolean("allow_webcam", fallback=True),
        allow_mic=s.getboolean("allow_mic", fallback=True),
        show_tray_icon=s.getboolean("show_tray_icon", fallback=True),
        notify_user_on_capture=s.getboolean("notify_user_on_capture", fallback=True),
        app_aliases=aliases,
    )
    if not cfg.bot_token or not cfg.admin_chat_ids:
        raise ValueError("config.ini thiếu bot_token hoặc admin_chat_ids")
    return cfg


def write_template(path: Path = CONFIG_PATH) -> None:
    """Sinh file mẫu khi cài đặt."""
    cp = configparser.ConfigParser()
    cp["agent"] = {
        "bot_token": "PUT_BOT_TOKEN_HERE",
        "admin_chat_ids": "123456789",
        "monitor_channel_id": "",
        "pc_name": _default_pc_name(),
        "heartbeat_seconds": "300",
        "rate_limit_per_min": "30",
        "unsafe_shell": "false",
        "allow_webcam": "true",
        "allow_mic": "true",
        "show_tray_icon": "true",
        "notify_user_on_capture": "true",
    }
    cp["aliases"] = {
        "excel": r"C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE",
        "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    }
    with path.open("w", encoding="utf-8") as f:
        cp.write(f)
