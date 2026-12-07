"""Console log format, and suppression of successful HTTP access records."""
import logging

LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"
# Uvicorn logs its general messages (startup, shutdown, WebSocket opens) on a logger
# named "uvicorn.error", whatever their level; show them as "uvicorn" so INFO lines
# do not read like errors. The level column still shows real warnings and errors.
DISPLAY_NAMES = {"uvicorn.error": "uvicorn"}


class LogFormatter(logging.Formatter):
    def format(self, record):
        shown = DISPLAY_NAMES.get(record.name)
        if shown is None:
            return super().format(record)
        original = record.name
        record.name = shown  # other handlers still see the real logger name afterwards
        try:
            return super().format(record)
        finally:
            record.name = original


def configure_console_logging(level=logging.INFO, stream=None):
    """Root handler used by the CLI (no-op if the root logger already has handlers)."""
    handler = logging.StreamHandler(stream)
    handler.setFormatter(LogFormatter(LOG_FORMAT))
    logging.basicConfig(level=level, handlers=[handler])


class AccessStatusFilter(logging.Filter):
    def __init__(self, log_success=False):
        super().__init__()
        self.log_success = log_success

    def filter(self, record):
        if self.log_success or record.levelno >= logging.WARNING:
            return True
        # Uvicorn's HTTP access tuple: client, method, path, HTTP version, status.
        # Unknown formats are kept rather than risking silent diagnostic loss.
        if not isinstance(record.args, tuple) or len(record.args) != 5:
            return True
        try:
            status = int(record.args[4])
        except (TypeError, ValueError, OverflowError):
            return True
        return not 100 <= status < 400


def configure_access_logging(log_success=False):
    if not isinstance(log_success, bool):
        raise ValueError("server.access_log_success must be a YAML boolean")
    logger = logging.getLogger("uvicorn.access")
    for item in list(logger.filters):
        if isinstance(item, AccessStatusFilter):
            logger.removeFilter(item)
    logger.addFilter(AccessStatusFilter(log_success))
