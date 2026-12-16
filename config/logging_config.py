
"""Central logging configuration for data-source loaders."""

import logging
from logging.handlers import RotatingFileHandler

from config.paths import LOG_DIR


LOG_FORMAT = (
    "%(asctime)s | %(levelname)s | %(name)s | "
    "%(filename)s:%(lineno)d | %(message)s"
)

DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

LOG_FILES = {
    "codal": "codal.log",
    "tsetmc": "tsetmc.log",
}


def get_logger(source: str) -> logging.Logger:
    """Return a dedicated logger for a data source."""

    source = source.strip().lower()

    if source not in LOG_FILES:
        raise ValueError(f"Unknown log source: {source}")

    logger = logging.getLogger(source.upper())

    logger.setLevel(logging.INFO)
    logger.propagate = False

    # Prevent duplicate handlers.
    if not any(
        getattr(handler, "_source_log_handler", False)
        for handler in logger.handlers
    ):

        LOG_DIR.mkdir(parents=True, exist_ok=True)

        handler = RotatingFileHandler(
            LOG_DIR / LOG_FILES[source],
            maxBytes=5 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )

        formatter = logging.Formatter(
            LOG_FORMAT,
            datefmt=DATE_FORMAT,
        )

        handler._source_log_handler = True

        handler.setFormatter(formatter)

        logger.addHandler(handler)

    return logger
