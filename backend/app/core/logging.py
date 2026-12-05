"""Structured logging with correlation IDs and sensitive-data masking."""

import contextvars
import logging
import re
from typing import Any, Dict
import structlog

correlation_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar(
    "correlation_id", default="-"
)

# Patterns for redacting sensitive data in logs
_MASK_PATTERNS = [
    # Credit/Debit card numbers (13-19 digits, optional spaces/dashes)
    (re.compile(r"\b(?:\d[ -]*?){13,19}\b"), "[REDACTED_CARD]"),
    # Indian PAN (e.g., ABCDE1234F)
    (re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"), "[REDACTED_PAN]"),
    # Indian Aadhaar (12 digits with optional spaces/dashes)
    (re.compile(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}\b"), "[REDACTED_AADHAAR]"),
    # US SSN
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
    # Email addresses
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    # Bearer tokens / API keys
    (re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), r"\1[REDACTED_TOKEN]"),
    # OTP / PIN mentions
    (re.compile(r"(?i)(otp|pin|cvv|password)\s*[:=is]+\s*['\"]?\d{3,8}['\"]?"), r"\1=[REDACTED]"),
]


def mask_sensitive_data(value: Any) -> Any:
    """Recursively mask PII and secrets in strings, dicts, and lists."""
    if isinstance(value, str):
        masked = value
        for pattern, replacement in _MASK_PATTERNS:
            masked = pattern.sub(replacement, masked)
        return masked
    if isinstance(value, dict):
        return {
            k: "[REDACTED]" if str(k).lower() in {"password", "secret", "token", "api_key", "authorization"} else mask_sensitive_data(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [mask_sensitive_data(item) for item in value]
    return value


def _add_correlation_id(_logger: Any, _method_name: str, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    event_dict["correlation_id"] = correlation_id_ctx.get()
    return event_dict


def _mask_event_dict(_logger: Any, _method_name: str, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    return mask_sensitive_data(event_dict)


def configure_logging(log_level: str = "INFO") -> None:
    """Configure structlog and standard logging."""
    level = getattr(logging, log_level.upper(), logging.INFO)
    logging.basicConfig(format="%(message)s", level=level)

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            _add_correlation_id,
            _mask_event_dict,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = "yubi_safety") -> structlog.stdlib.BoundLogger:
    """Return a structured logger bound with the given name."""
    return structlog.get_logger(name)
