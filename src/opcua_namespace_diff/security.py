from __future__ import annotations

import os
import re
from typing import Any

SENSITIVE_KEYWORDS = ("password", "passwd", "pwd", "secret", "token", "credential")
USERINFO_PATTERN = re.compile(r"(?P<prefix>^[a-zA-Z][a-zA-Z0-9+.-]*://)(?P<userinfo>[^/@]+@)")


def read_password_from_env(env_name: str | None) -> str | None:
    if not env_name:
        return None
    value = os.environ.get(env_name)
    if value is None:
        raise RuntimeError(f"environment variable {env_name!r} is not set")
    return value


def sanitize_endpoint(endpoint: str | None) -> str | None:
    """Redact URL userinfo if someone passes credentials in an endpoint string."""

    if endpoint is None:
        return None

    def replacement(match: re.Match[str]) -> str:
        userinfo = match.group("userinfo")
        if ":" in userinfo:
            username = userinfo.split(":", 1)[0]
            return f"{match.group('prefix')}{username}:***@"
        return f"{match.group('prefix')}***@"

    return USERINFO_PATTERN.sub(replacement, endpoint)


def redact_sensitive_mapping(value: Any) -> Any:
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, item in value.items():
            key_text = str(key).lower()
            if any(keyword in key_text for keyword in SENSITIVE_KEYWORDS):
                redacted[str(key)] = "***"
            else:
                redacted[str(key)] = redact_sensitive_mapping(item)
        return redacted
    if isinstance(value, list):
        return [redact_sensitive_mapping(item) for item in value]
    return value
