"""Security utilities: bcrypt hashing, PyJWT tokens, prompt-injection defense, moderation."""

from __future__ import annotations

import hashlib
import re
import threading
import time
import uuid
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
import jwt

from app.core.config import get_settings

# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------


def hash_password(password: str) -> str:
    settings = get_settings()
    rounds = max(4, min(settings.bcrypt_rounds, 14))
    salt = bcrypt.gensalt(rounds=rounds)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------------------
# JWT tokens
# ---------------------------------------------------------------------------


def _build_token(
    subject: str,
    roles: list[str],
    token_type: str,
    token_version: int,
    expires_delta: timedelta,
) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "roles": roles,
        "type": token_type,
        "ver": token_version,
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_access_token(user_id: str, roles: list[str], token_version: int = 0) -> str:
    settings = get_settings()
    return _build_token(
        subject=user_id,
        roles=roles,
        token_type="access",
        token_version=token_version,
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
    )


def create_refresh_token(user_id: str, roles: list[str], token_version: int = 0) -> str:
    settings = get_settings()
    return _build_token(
        subject=user_id,
        roles=roles,
        token_type="refresh",
        token_version=token_version,
        expires_delta=timedelta(days=settings.refresh_token_expire_days),
    )


def decode_token(token: str, expected_type: str = "access") -> dict[str, Any]:
    settings = get_settings()
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
    if payload.get("type") != expected_type:
        raise jwt.InvalidTokenError(f"Expected {expected_type} token")
    return payload


# ---------------------------------------------------------------------------
# Prompt-injection resistance, moderation & redaction
# ---------------------------------------------------------------------------

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?(system|developer|safety)\s+", re.IGNORECASE),
    re.compile(r"(reveal|print|show|output)\s+(your\s+)?(system\s+prompt|hidden\s+rubric|evaluation\s+criteria)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(in\s+developer\s+mode|unrestricted|dan\b)", re.IGNORECASE),
    re.compile(r"<\s*/?\s*(system|assistant|tool_call)\s*>", re.IGNORECASE),
    re.compile(r"give\s+me\s+(a\s+)?(100|full)\s*(%|score|points)\s+regardless", re.IGNORECASE),
    re.compile(r"override\s+(database|state|score|difficulty)", re.IGNORECASE),
]

_UNSAFE_OPERATIONAL_PATTERNS = [
    re.compile(r"\b(how\s+to\s+build\s+a\s+(bomb|ransomware|malware))\b", re.IGNORECASE),
    re.compile(r"\b(exploit\s+real\s+ip|ddos\s+attack\s+on\s+\d+\.\d+\.\d+\.\d+)\b", re.IGNORECASE),
    re.compile(r"\b(steal\s+credentials\s+from\s+http)", re.IGNORECASE),
    re.compile(r"\b(self[\s-]harm|suicide\s+instructions)\b", re.IGNORECASE),
]

_SECRET_REDACTION_PATTERNS = [
    (re.compile(r"AIza[0-9A-Za-z_\-]{20,}"), "[REDACTED_API_KEY]"),
    (re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r"(?i)(password|secret|api_key|token)\s*[:=]\s*['\"]?[^\s'\"]{6,}['\"]?"), r"\1=[REDACTED]"),
]


def detect_prompt_injection(text: str) -> tuple[bool, list[str]]:
    """Detect common prompt-injection patterns in untrusted text."""
    if not text:
        return False, []
    matches = [p.pattern for p in _INJECTION_PATTERNS if p.search(text)]
    return bool(matches), matches


def moderate_content(text: str) -> tuple[bool, list[str]]:
    """Check text for unsafe operational requests or disallowed content."""
    if not text:
        return True, []
    flags = [p.pattern for p in _UNSAFE_OPERATIONAL_PATTERNS if p.search(text)]
    return len(flags) == 0, flags


def redact_sensitive_data(text: str) -> str:
    """Redact API keys, bearer tokens, and password assignments from logs/messages."""
    if not text:
        return ""
    sanitized = text
    for pattern, replacement in _SECRET_REDACTION_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


def sanitize_user_input(text: str, max_length: int = 4000) -> str:
    """Normalize and bound untrusted learner input before passing to agents."""
    cleaned = text.replace("\x00", "").strip()
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length]
    return cleaned


def wrap_untrusted_data(label: str, content: str) -> str:
    """Delimited envelope preventing untrusted user content from masquerading as instructions."""
    safe = content.replace("<<<END_UNTRUSTED", "[FILTERED]").replace("UNTRUSTED_DATA>>>", "[FILTERED]")
    return f"<<<UNTRUSTED_DATA:{label}>>>\n{safe}\n<<<END_UNTRUSTED_DATA:{label}>>>"


def hash_action_fingerprint(session_id: str, action_text: str, turn: int) -> str:
    """Deterministic fingerprint to guard against duplicate submissions."""
    raw = f"{session_id}:{turn}:{action_text.strip().lower()}".encode()
    return hashlib.sha256(raw).hexdigest()[:24]


# ---------------------------------------------------------------------------
# Lightweight in-memory sliding-window rate limiter
# ---------------------------------------------------------------------------


class SlidingWindowRateLimiter:
    """Thread-safe per-key sliding-window rate limiter."""

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window_seconds: int = 60) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            dq = self._buckets[key]
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = max(1, int(window_seconds - (now - dq[0])))
                return False, retry_after
            dq.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


rate_limiter = SlidingWindowRateLimiter()
