"""Logging for every service, with the standard library only.

Call setup_logging() once when a service starts. Everywhere else:
    logger = logging.getLogger(__name__)
"""

import logging
import logging.config
from contextvars import ContextVar

from config.config import BYTES_PER_MB, ROOT, LoggingSettings

# Set once per request, so every log line of a check carries its ID.
check_id_var: ContextVar[str] = ContextVar("check_id", default="-")

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s check=%(check_id)s %(message)s"


class CheckIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.check_id = check_id_var.get()
        return True


def setup_logging(service_name: str, settings: LoggingSettings, *, access_log: bool = True) -> None:
    """Log to the terminal and to <dir>/<service_name>/<service_name>.log.

    With access_log, Uvicorn's request lines go to access.log in the same folder; without it they
    are dropped. Each service has
    its own folder because Python does not support several processes writing to one log file.
    """
    log_dir = ROOT / settings.dir / service_name
    log_dir.mkdir(parents=True, exist_ok=True)

    def rotating_file(name: str) -> dict:
        return {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": str(log_dir / name),
            "maxBytes": int(settings.max_file_mb * BYTES_PER_MB),
            "backupCount": settings.backup_count,
            "encoding": "utf-8",
            "formatter": "standard",
            "filters": ["check_id"],
        }

    handlers = {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
            "filters": ["check_id"],
        },
        "service_file": rotating_file(f"{service_name}.log"),
    }
    # Uvicorn installs its own handlers. Clear them so its messages use ours.
    library_loggers = {
        "uvicorn": {"handlers": [], "propagate": True},
        "httpx": {"level": "WARNING"},  # one line per call is noise: access.log has them
    }
    if access_log:
        handlers["access_file"] = rotating_file("access.log")
        library_loggers["uvicorn.access"] = {
            "handlers": ["console", "access_file"],
            "propagate": False,
        }
    else:
        library_loggers["uvicorn.access"] = {"level": "WARNING"}

    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "filters": {"check_id": {"()": CheckIdFilter}},
            "formatters": {"standard": {"format": LOG_FORMAT}},
            "handlers": handlers,
            "loggers": library_loggers,
            "root": {"level": settings.level, "handlers": ["console", "service_file"]},
        }
    )
