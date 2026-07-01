"""
kage_trade.bot.logging_config
=============================
Centralised logging configuration for KageTrade.

Sets up:
- A RotatingFileHandler writing JSON-style records to ``logs/trading_bot.log``
  (max 5 MB per file, 3 back-ups).
- A StreamHandler for human-readable console output at INFO level.
- Third-party library loggers (urllib3, requests, binance) suppressed to WARNING.

Call ``setup_logging()`` exactly once at application start (done by ``cli.py``).
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

_NOISY_LOGGERS = [
    "urllib3",
    "requests",
    "binance",
    "asyncio",
]


def setup_logging() -> None:
    """Configure root logger with file + console handlers.

    The file handler captures DEBUG and above (all detail incl. payloads).
    The console handler shows INFO and above (human-readable summaries only).
    Third-party library loggers are clamped to WARNING so they do not pollute
    either output stream during normal operation.

    Returns:
        None
    """
    os.makedirs(LOG_DIR, exist_ok=True)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)

    # Avoid adding duplicate handlers on repeated calls (e.g. during tests).
    if root.handlers:
        return

    # ── File handler ──────────────────────────────────────────────────────────
    file_fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_fmt)
    root.addHandler(file_handler)

    # ── Console handler ───────────────────────────────────────────────────────
    console_fmt = logging.Formatter("%(levelname)s: %(message)s")
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_fmt)
    root.addHandler(console_handler)

    # ── Suppress noisy third-party loggers ───────────────────────────────────
    for name in _NOISY_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)
