import logging
import os
from datetime import datetime

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
os.makedirs(LOG_DIR, exist_ok=True)


def setup_logger(name: str = "trading_bot") -> logging.Logger:
    """
    Set up a logger that writes structured logs to both a file and the console.
    File: logs/trading_bot_YYYY-MM-DD.log
    Console: WARNING and above only (keeps CLI output clean)
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger  # already configured; avoid duplicate handlers

    logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(module)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ── File handler: everything (DEBUG+) ──────────────────────────────────
    log_file = os.path.join(LOG_DIR, f"trading_bot_{datetime.now():%Y-%m-%d}.log")
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # ── Console handler: WARNING+ so CLI stdout stays readable ─────────────
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger
