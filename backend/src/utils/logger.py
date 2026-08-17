import logging
import os
import sys

_CONFIGURED = False

def _configure_root_logging():
    global _CONFIGURED
    if _CONFIGURED:
        return

    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers = [handler]

    # Quiet down noisy third-party loggers unless DEBUG is explicitly requested.
    if level > logging.DEBUG:
        for noisy in ("httpx", "urllib3", "faiss", "sentence_transformers"):
            logging.getLogger(noisy).setLevel(logging.WARNING)

    _CONFIGURED = True

def get_logger(name: str) -> logging.Logger:
    """Return a module-level logger with the app's standard configuration."""
    _configure_root_logging()
    return logging.getLogger(name)
