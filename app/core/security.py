from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import threading
import time
import bcrypt
import jwt

from app.core.config import get_settings


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against its bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def _create_token(subject: str, token_type: str, expires_delta: timedelta, extra: dict | None = None) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload: dict = {
        "sub": subject,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def create_access_token(user_id: int) -> str:
    settings = get_settings()
    return _create_token(str(user_id), "access", timedelta(minutes=settings.access_token_expire_minutes))


def create_refresh_token(user_id: int) -> str:
    settings = get_settings()
    return _create_token(str(user_id), "refresh", timedelta(days=settings.refresh_token_expire_days))


def create_email_verification_token(user_id: int, email: str) -> str:
    settings = get_settings()
    return _create_token(
        str(user_id),
        "email_verify",
        timedelta(hours=settings.email_verify_token_expire_hours),
        extra={"email": email},
    )


def create_password_reset_token(user_id: int, email: str) -> str:
    settings = get_settings()
    return _create_token(
        str(user_id),
        "password_reset",
        timedelta(hours=settings.password_reset_token_expire_hours),
        extra={"email": email},
    )


def decode_token(token: str, expected_type: str) -> dict:
    """Decode and validate a JWT token's signature, expiration, and type."""
    settings = get_settings()
    payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    if payload.get("type") != expected_type:
        raise jwt.InvalidTokenError(f"Unexpected token type: expected {expected_type}")
    return payload


class SlidingWindowRateLimiter:
    """In-memory thread-safe sliding-window rate limiter for login attempts."""

    def __init__(self, max_attempts: int, window_seconds: int) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check_and_record(self, key: str) -> bool:
        """Record an attempt and return True if allowed, False if rate limited."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            q = self._attempts[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= self.max_attempts:
                return False
            q.append(now)
            return True

    def reset(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._attempts.clear()
            else:
                self._attempts.pop(key, None)


_settings = get_settings()
login_rate_limiter = SlidingWindowRateLimiter(
    max_attempts=_settings.login_rate_limit_max_attempts,
    window_seconds=_settings.login_rate_limit_window_seconds,
)
