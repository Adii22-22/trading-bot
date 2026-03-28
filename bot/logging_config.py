import logging
import os
from datetime import datetime

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

LOG_FILE = os.path.join(LOG_DIR, f"trading_bot_{datetime.now().strftime('%Y%m%d')}.log")


def setup_logger(name: str = "trading_bot") -> logging.Logger:
    """
    Set up a logger that writes structured logs to a file (DEBUG+)
    and clean messages to the console (INFO+).
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger  # Already configured, avoid duplicate handlers

    logger.setLevel(logging.DEBUG)

    # ── File handler (verbose — every API req/resp/error) ──────────────────
    file_fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(module)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_fmt)

    # ── Console handler (clean — INFO and above only) ───────────────────────
    console_fmt = logging.Formatter(fmt="%(levelname)-8s %(message)s")
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_fmt)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    logger.debug("Logger initialised. Log file: %s", LOG_FILE)
    return logger
