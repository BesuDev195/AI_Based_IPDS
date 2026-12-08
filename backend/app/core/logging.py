"""Structured logging configuration for AI-NIDPS.
"""

import logging
import sys
from app.config import settings


def setup_logging() -> logging.Logger:
    """Configures application-wide logging format and log levels."""
    log_level = logging.DEBUG if settings.DEBUG else logging.INFO

    # Custom log format with timestamp, module, level and message
    log_format = (
        "[%(asctime)s] [%(levelname)s] [%(name)s:%(lineno)d] - %(message)s"
    )
    date_format = "%Y-%m-%d %H:%M:%S"

    logging.basicConfig(
        level=log_level,
        format=log_format,
        datefmt=date_format,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )

    # Reduce noisy logs from third-party libraries if needed
    logging.getLogger("uvicorn.access").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.INFO if settings.DEBUG else logging.WARNING
    )

    logger = logging.getLogger("ai_nidps")
    logger.setLevel(log_level)
    return logger


logger = setup_logging()
