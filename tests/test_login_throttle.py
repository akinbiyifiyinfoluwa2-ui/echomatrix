"""Tests for administrator login throttling."""

from quantlab.login_throttle import (
    clear_login_failures,
    login_allowed,
    record_login_failure,
)


def test_five_failures_trigger_temporary_lockout() -> None:
    key = "throttle-test-five"
    clear_login_failures(key)
    for attempt in range(5):
        record_login_failure(key, now=100 + attempt)
    assert not login_allowed(key, now=105)
    assert login_allowed(key, now=100 + 5 * 60 * 15)


def test_successful_login_can_clear_failures() -> None:
    key = "throttle-test-clear"
    clear_login_failures(key)
    for attempt in range(5):
        record_login_failure(key, now=200 + attempt)
    assert not login_allowed(key, now=205)
    clear_login_failures(key)
    assert login_allowed(key, now=205)
