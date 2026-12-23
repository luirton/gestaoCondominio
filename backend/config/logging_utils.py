import json
import logging
from datetime import datetime, timezone

SENSITIVE_KEY_MARKERS = (
    "password",
    "senha",
    "token",
    "authorization",
    "secret",
    "cpf",
    "api_key",
)
REDACTED_VALUE = "***"

_STANDARD_RECORD_ATTRS = frozenset(
    logging.LogRecord("", 0, "", 0, "", (), None).__dict__.keys()
) | {"message", "asctime"}


def _is_sensitive_key(key) -> bool:
    normalized = str(key).lower()
    return any(marker in normalized for marker in SENSITIVE_KEY_MARKERS)


def _redact_value(value):
    if isinstance(value, dict):
        return {
            key: REDACTED_VALUE if _is_sensitive_key(key) else _redact_value(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_value(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_redact_value(item) for item in value)
    return value


class JsonLogFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc)
            .isoformat()
            .replace("+00:00", "Z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "lineno": record.lineno,
            "exception": self.formatException(record.exc_info) if record.exc_info else None,
        }
        return json.dumps(payload, ensure_ascii=False)


class SensitiveDataFilter(logging.Filter):
    def filter(self, record):
        if isinstance(record.args, dict):
            record.args = _redact_value(record.args)
        elif isinstance(record.args, tuple):
            record.args = tuple(_redact_value(arg) for arg in record.args)

        for key in list(record.__dict__.keys()):
            if key in _STANDARD_RECORD_ATTRS:
                continue
            value = record.__dict__[key]
            if _is_sensitive_key(key):
                record.__dict__[key] = REDACTED_VALUE
            else:
                record.__dict__[key] = _redact_value(value)
        return True
