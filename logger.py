"""Logging configuration for Tennis Analytics pipeline.

Ensures structured logging to console and file, while strictly sanitizing
and redacting sensitive credentials such as API keys.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from src.config import Config, mask_api_key


class SensitiveDataFilter(logging.Filter):
    """Logging filter that redacts API keys and sensitive tokens."""

    def __init__(self, key_to_redact: Optional[str] = None):
        super().__init__()
        self.key_to_redact = key_to_redact or Config.API_KEY
        self.masked = mask_api_key(self.key_to_redact) if self.key_to_redact else "***"

    def filter(self, record: logging.LogRecord) -> bool:
        if self.key_to_redact and isinstance(record.msg, str):
            record.msg = record.msg.replace(self.key_to_redact, self.masked)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: (v.replace(self.key_to_redact, self.masked) if isinstance(v, str) and self.key_to_redact else v)
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    arg.replace(self.key_to_redact, self.masked) if isinstance(arg, str) and self.key_to_redact else arg
                    for arg in record.args
                )
        return True


_configured = False


def setup_logging(log_level: int = logging.INFO) -> None:
    """Configure root logger with console and rotating file handlers."""
    global _configured
    if _configured:
        return

    Config.ensure_directories()
    log_file = Config.LOGS_DIR / "tennis_analytics.log"

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Remove existing handlers to avoid duplicates
    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    sensitive_filter = SensitiveDataFilter()

    # Console Handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(sensitive_filter)
    root_logger.addHandler(console_handler)

    # File Handler
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    file_handler.addFilter(sensitive_filter)
    root_logger.addHandler(file_handler)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Retrieve a configured logger by name."""
    if not _configured:
        setup_logging()
    return logging.getLogger(name)
