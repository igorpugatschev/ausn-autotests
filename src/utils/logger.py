"""
Logging utility with loguru.

Provides configured logger for the entire framework.
"""

import sys

from loguru import logger

from src.config.settings import settings


def setup_logger(
    level: str | None = None,
    log_file: str | None = None,
    format_string: str | None = None,
) -> None:
    """
    Configure logger for the application.

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
        log_file: Optional log file path.
        format_string: Custom log format string.

    Example:
        >>> setup_logger(level="DEBUG", log_file="logs/test.log")
        >>> logger.info("Application started")
    """
    level = level or settings.log_level
    log_file = log_file or settings.log_file

    default_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )

    format_string = format_string or default_format

    # Remove default handler
    logger.remove()

    # Add console handler
    logger.add(
        sys.stdout,
        format=format_string,
        level=level,
        colorize=True,
    )

    # Add file handler if specified
    if log_file:
        logger.add(
            log_file,
            format=format_string,
            level=level,
            rotation="10 MB",
            retention="7 days",
            compression="zip",
        )

    logger.info(f"Logger configured (level={level}, file={log_file})")


# Export logger instance
__all__ = ["logger", "setup_logger"]
