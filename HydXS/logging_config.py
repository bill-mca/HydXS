"""
Logging configuration for HydXS.
Provides structured logging with configurable verbosity.
"""

import logging
import sys
from typing import Optional


class HydXSLogger:
    """
    Custom logger for HydXS with consistent formatting.
    """

    _instance: Optional[logging.Logger] = None
    _configured = False

    @classmethod
    def get_logger(cls, name: str = "HydXS") -> logging.Logger:
        """
        Get or create the HydXS logger instance.

        Args:
            name: Logger name (default: "HydXS")

        Returns:
            Configured logger instance
        """
        if cls._instance is None:
            cls._instance = logging.getLogger(name)

        if not cls._configured:
            cls.configure()

        return cls._instance

    @classmethod
    def configure(
        cls,
        level: int = logging.WARNING,
        log_file: Optional[str] = None,
        format_string: Optional[str] = None
    ) -> None:
        """
        Configure the logger with handlers and formatting.

        Args:
            level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            log_file: Optional file path to write logs
            format_string: Custom format string
        """
        if cls._instance is None:
            cls._instance = logging.getLogger("HydXS")

        # Clear existing handlers
        cls._instance.handlers.clear()

        # Set level
        cls._instance.setLevel(level)

        # Default format
        if format_string is None:
            format_string = (
                "%(asctime)s - %(name)s - %(levelname)s - "
                "%(filename)s:%(lineno)d - %(message)s"
            )

        formatter = logging.Formatter(format_string)

        # Console handler (stderr)
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        cls._instance.addHandler(console_handler)

        # File handler (if requested)
        if log_file:
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(level)
            file_handler.setFormatter(formatter)
            cls._instance.addHandler(file_handler)

        cls._configured = True

    @classmethod
    def set_level(cls, level: int) -> None:
        """
        Set the logging level.

        Args:
            level: Logging level constant
        """
        if cls._instance:
            cls._instance.setLevel(level)
            for handler in cls._instance.handlers:
                handler.setLevel(level)


# Convenience function
def get_logger(name: str = "HydXS") -> logging.Logger:
    """
    Get a configured logger instance.

    Args:
        name: Logger name

    Returns:
        Configured logger
    """
    return HydXSLogger.get_logger(name)


# Level mapping for easy access
LEVELS = {
    'DEBUG': logging.DEBUG,
    'INFO': logging.INFO,
    'WARNING': logging.WARNING,
    'ERROR': logging.ERROR,
    'CRITICAL': logging.CRITICAL
}
