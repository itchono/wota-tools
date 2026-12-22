import logging
from logging.config import dictConfig

logger = logging.getLogger(__name__)

# dict config
logging_config = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s [%(name)s/%(levelname)s] %(message)s",
            "datefmt": "%H:%M:%S",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "default",
            "level": logging.INFO,
        },
    },
    "root": {
        "handlers": ["console"],
        "level": logging.INFO,
    },
}

dictConfig(logging_config)
