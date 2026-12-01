"""Structured JSON logging for the dashboard.

Each event is one JSON object per line on stdout, which is the stream that
gunicorn and the Railway runtime capture. Dynamic values travel in fields and
the message stays constant, so log tooling can group events by message.
"""
import datetime as dt
import json
import logging
import os
import sys

SERVICE_NAME = "crypto-dashboard"
BASE_LOGGER = "crypto_dashboard"

_configured = False


def _iso_utc(timestamp):
    return dt.datetime.fromtimestamp(timestamp, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "timestamp": _iso_utc(record.created),
            "level": record.levelname,
            "logger": record.name,
            "service": SERVICE_NAME,
            "environment": os.getenv("RAILWAY_ENVIRONMENT_NAME") or os.getenv("ENVIRONMENT") or "local",
            "message": record.getMessage(),
        }
        context = getattr(record, "context", None)
        if isinstance(context, dict):
            payload.update(context)
        if record.exc_info and record.exc_info[0] is not None:
            payload["error_type"] = record.exc_info[0].__name__
            payload["error_message"] = str(record.exc_info[1])
            payload["error_stack"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str, sort_keys=True)


def configure():
    """Attach the JSON handler to the application logger once."""
    global _configured
    if _configured:
        return
    logger = logging.getLogger(BASE_LOGGER)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.handlers = [handler]
    logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
    logger.propagate = False
    _configured = True


def get_logger(name=None):
    configure()
    return logging.getLogger(BASE_LOGGER if not name else "%s.%s" % (BASE_LOGGER, name))


def log_event(logger, level, message, error=None, **fields):
    """Emit one structured event. `error` is an exception whose type, message
    and stack are added as fields so the failure keeps its context."""
    if error is None:
        logger.log(level, message, extra={"context": fields})
    else:
        logger.log(
            level,
            message,
            extra={"context": fields},
            exc_info=(type(error), error, error.__traceback__),
        )
