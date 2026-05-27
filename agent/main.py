"""Entry point của agent — long-polling Telegram."""
from __future__ import annotations
import asyncio
import socket
import sys
import time
from pathlib import Path

from loguru import logger
from telegram.ext import ApplicationBuilder

from . import config as cfgmod
from .handlers import register_all

VERSION = "1.0.0"


def setup_logging() -> None:
    logger.remove()
    logger.add(sys.stderr, level="INFO")
    logger.add(
        cfgmod.LOG_DIR / "agent_{time:YYYYMMDD}.log",
        rotation="10 MB", retention=7, level="DEBUG", encoding="utf-8",
    )


async def heartbeat(app, cfg) -> None:
    """Báo còn sống về monitor channel mỗi N giây."""
    if not cfg.monitor_channel_id:
        return
    while True:
        try:
            await app.bot.send_message(
                chat_id=cfg.monitor_channel_id,
                text=f"💓 `{cfg.pc_name}` v{VERSION} {socket.gethostname()}",
                parse_mode="Markdown",
            )
        except Exception as e:
            logger.warning(f"heartbeat fail: {e}")
        await asyncio.sleep(cfg.heartbeat_seconds)


async def post_init(app):
    cfg = app.bot_data["config"]
    logger.info(f"Agent started: pc_name={cfg.pc_name}  admins={cfg.admin_chat_ids}")
    asyncio.create_task(heartbeat(app, cfg))
    # Báo lên admin đầu tiên rằng agent online
    try:
        await app.bot.send_message(
            chat_id=cfg.admin_chat_ids[0],
            text=f"✅ `{cfg.pc_name}` online — v{VERSION}",
            parse_mode="Markdown",
        )
    except Exception:
        pass


def main() -> None:
    setup_logging()
    try:
        cfg = cfgmod.load()
    except Exception as e:
        logger.error(f"Config error: {e}")
        sys.exit(2)

    app = (
        ApplicationBuilder()
        .token(cfg.bot_token)
        .post_init(post_init)
        .build()
    )
    app.bot_data["config"] = cfg
    app.bot_data["version"] = VERSION

    register_all(app)
    logger.info(f"PCBot v{VERSION} polling… pc={cfg.pc_name}")
    app.run_polling(drop_pending_updates=True, allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    main()
