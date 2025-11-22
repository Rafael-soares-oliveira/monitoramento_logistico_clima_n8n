import logging
import sys
from datetime import UTC, datetime
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path


def setup_logger(name: str, log_dir: str = "logs") -> logging.Logger:

    # Directory
    folder = Path(log_dir).resolve()
    folder.mkdir(parents=True, exist_ok=True)

    if not name or not isinstance(name, str):
        raise ValueError("Nome atribuído ao logger não deve estar vazio.")

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    has_file_handler = any(
        isinstance(h, TimedRotatingFileHandler) for h in logger.handlers
    )

    if has_file_handler:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s - [%(levelname)s] %(name)s - %(message)s"
    )

    # Use stderr to avoid polluting the JSON that goes to n8n via stdout
    has_stream_handler = any(
        isinstance(h, logging.StreamHandler) for h in logger.handlers
    )
    if not has_stream_handler:
        stream_handler = logging.StreamHandler(sys.stderr)
        stream_handler.setFormatter(formatter)
        logger.addHandler(stream_handler)

    # Log filename
    date_str = datetime.now(UTC).strftime("%Y%m%d")
    log_filename = f"{date_str}.log"
    log_path = Path(log_dir) / log_filename

    # File Handler com Rotação
    file_handler = TimedRotatingFileHandler(
        filename=str(log_path),
        when="MIDNIGHT",
        interval=1,
        backupCount=30,
        encoding="utf-8",
        utc=True,
    )
    file_handler.setFormatter(formatter)
    file_handler.suffix = "%Y%m%d.log"
    logger.addHandler(file_handler)

    return logger
