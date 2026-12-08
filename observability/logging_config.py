import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOGGER_NAME = "ops_brain"
MAX_LOG_BYTES = 5 * 1024 * 1024
BACKUP_COUNT = 3


def configure_logging(log_file: str | Path | None = None) -> logging.Logger:
    """Configure the application logger to write rotating logs under the project."""
    configured_path = log_file or os.getenv("OPS_BRAIN_LOG_FILE")
    path = Path(configured_path) if configured_path else PROJECT_ROOT / "logs" / "ops-brain.log"
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    path = path.resolve()

    logger = logging.getLogger(LOGGER_NAME)
    logger.propagate = False

    level_name = os.getenv("OPS_BRAIN_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, None)
    if not isinstance(level, int):
        raise ValueError(f"Invalid OPS_BRAIN_LOG_LEVEL: {level_name}")
    logger.setLevel(level)

    for handler in logger.handlers[:]:
        if getattr(handler, "_ops_brain_file_path", None) == str(path):
            return logger
        if getattr(handler, "_ops_brain_file_handler", False):
            logger.removeHandler(handler)
            handler.close()

    path.parent.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        path,
        maxBytes=MAX_LOG_BYTES,
        backupCount=BACKUP_COUNT,
        encoding="utf-8",
    )
    handler._ops_brain_file_handler = True
    handler._ops_brain_file_path = str(path)
    handler.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s"
    ))
    logger.addHandler(handler)
    return logger


logger = configure_logging()
