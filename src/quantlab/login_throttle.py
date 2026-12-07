"""Small per-process login throttling guard.

Production deployments must additionally enforce rate limits at the hosting edge.
"""

from collections import deque
from threading import Lock
from time import monotonic

_WINDOW_SECONDS = 15 * 60
_MAX_FAILURES = 5
_attempts: dict[str, deque[float]] = {}
_lock = Lock()


def login_allowed(client_key: str, *, now: float | None = None) -> bool:
    """Return whether this client has fewer than five recent failed logins."""
    current = monotonic() if now is None else now
    with _lock:
        failures = _attempts.setdefault(client_key, deque())
        while failures and current - failures[0] >= _WINDOW_SECONDS:
            failures.popleft()
        return len(failures) < _MAX_FAILURES


def record_login_failure(client_key: str, *, now: float | None = None) -> None:
    """Record one failed login attempt."""
    current = monotonic() if now is None else now
    with _lock:
        failures = _attempts.setdefault(client_key, deque())
        while failures and current - failures[0] >= _WINDOW_SECONDS:
            failures.popleft()
        failures.append(current)


def clear_login_failures(client_key: str) -> None:
    """Clear failed attempts after successful authentication."""
    with _lock:
        _attempts.pop(client_key, None)
