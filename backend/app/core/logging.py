import logging
import re
import sys


class SecretRedactingFilter(logging.Filter):
    """Redacts potential API keys, bearer tokens, and secrets from log records."""

    _patterns = [
        re.compile(r"(AIza[0-9A-Za-z\-_]{20,})"),
        re.compile(r"(Bearer\s+[A-Za-z0-9\-_\.]+)", re.IGNORECASE),
        re.compile(r"(api_key|apikey|secret|password|token)=([^&\s]+)", re.IGNORECASE),
    ]

    def filter(self, record: logging.LogRecord) -> bool:
        msg = str(record.getMessage())
        for pattern in self._patterns:
            msg = pattern.sub("[REDACTED]", msg)
        record.msg = msg
        record.args = ()
        return True


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger("clashmind")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)
        handler.addFilter(SecretRedactingFilter())
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger


logger = setup_logging()
