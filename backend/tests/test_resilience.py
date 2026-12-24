# backend/tests/test_resilience.py

import asyncio
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.exc import OperationalError

from app.services.latency import ping_with_retry
from app.services.resilience import (
    calculate_backoff,
    commit_with_retry,
    retry_async,
    retry_sync,
)
from app.services.speedtest import run_speedtest_async


def test_calculate_backoff_caps_at_max_delay():
    delays = [calculate_backoff(i, base_delay=0.1, backoff_factor=2.0, max_delay=0.5) for i in range(5)]
    assert delays == [0.1, 0.2, 0.4, 0.5, 0.5]


def test_retry_sync_exponential_backoff_recovers():
    attempts = {"count": 0}
    sleeps = []

    def flaky():
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise OSError("transient socket error")
        return "ok"

    result = retry_sync(
        flaky,
        retries=3,
        base_delay=0.1,
        backoff_factor=2.0,
        max_delay=1.0,
        retry_exceptions=(OSError,),
        sleep_fn=sleeps.append,
    )

    assert result == "ok"
    assert attempts["count"] == 3
    assert sleeps == [pytest.approx(0.1), pytest.approx(0.2)]


def test_retry_sync_exhausts_and_ignores_non_retryable():
    sleeps = []

    def always_fails():
        raise OSError("persistent failure")

    with pytest.raises(OSError, match="persistent failure"):
        retry_sync(
            always_fails,
            retries=2,
            base_delay=0.05,
            retry_exceptions=(OSError,),
            sleep_fn=sleeps.append,
        )
    assert len(sleeps) == 2

    def value_error():
        raise ValueError("bad input")

    with pytest.raises(ValueError, match="bad input"):
        retry_sync(value_error, retries=3, retry_exceptions=(OSError,), sleep_fn=sleeps.append)


@pytest.mark.asyncio
async def test_retry_async_enforces_timeout_and_recovers():
    attempts = {"count": 0}
    sleeps = []

    async def fake_sleep(delay: float):
        sleeps.append(delay)

    async def slow_then_fast():
        attempts["count"] += 1
        if attempts["count"] == 1:
            await asyncio.sleep(0.2)
            return "too_late"
        return "recovered"

    result = await retry_async(
        slow_then_fast,
        retries=2,
        base_delay=0.05,
        backoff_factor=2.0,
        timeout=0.02,
        retry_exceptions=(asyncio.TimeoutError,),
        sleep_fn=fake_sleep,
    )

    assert result == "recovered"
    assert attempts["count"] == 2
    assert sleeps == [pytest.approx(0.05)]


@pytest.mark.asyncio
async def test_retry_async_raises_timeout_when_all_attempts_hang():
    sleeps = []

    async def fake_sleep(delay: float):
        sleeps.append(delay)

    async def always_hangs():
        await asyncio.sleep(0.2)
        return "never"

    with pytest.raises(asyncio.TimeoutError):
        await retry_async(
            always_hangs,
            retries=2,
            base_delay=0.02,
            backoff_factor=2.0,
            timeout=0.01,
            retry_exceptions=(asyncio.TimeoutError,),
            sleep_fn=fake_sleep,
        )

    assert sleeps == [pytest.approx(0.02), pytest.approx(0.04)]


def test_commit_with_retry_rolls_back_and_recovers():
    db = MagicMock()
    sleeps = []
    db.commit.side_effect = [
        OperationalError("COMMIT", {}, Exception("database is locked")),
        OperationalError("COMMIT", {}, Exception("database is locked")),
        None,
    ]

    commit_with_retry(db, retries=3, base_delay=0.05, backoff_factor=2.0, sleep_fn=sleeps.append)

    assert db.commit.call_count == 3
    assert db.rollback.call_count == 2
    assert sleeps == [pytest.approx(0.05), pytest.approx(0.1)]


def test_commit_with_retry_exhausted_rolls_back_and_raises():
    db = MagicMock()
    sleeps = []
    db.commit.side_effect = OperationalError("COMMIT", {}, Exception("database is locked"))

    with pytest.raises(OperationalError):
        commit_with_retry(db, retries=2, base_delay=0.01, sleep_fn=sleeps.append)

    assert db.commit.call_count == 3
    # 2 intermediate rollbacks + 1 final rollback after exhaustion
    assert db.rollback.call_count == 3


def test_ping_with_retry_recovers_from_oserror():
    with patch("app.services.latency.tcp_probe", side_effect=[OSError("temporary failure"), 0.014]), \
         patch("app.services.resilience.time.sleep", return_value=None):
        rtt = ping_with_retry("8.8.8.8", timeout=1.0, retries=2, base_delay=0.01)
        assert rtt == 0.014


@pytest.mark.asyncio
async def test_speedtest_async_retries_and_times_out():
    calls = {"count": 0}

    def mock_sync_speedtest():
        calls["count"] += 1
        if calls["count"] == 1:
            raise ConnectionError("Speedtest endpoint reset")
        return {"download_mbps": 80.0, "upload_mbps": 35.0, "ping_ms": 14.0}

    with patch("app.services.speedtest.run_speedtest_sync", side_effect=mock_sync_speedtest):
        result = await run_speedtest_async(timeout=2.0, retries=2, base_delay=0.01)
        assert result["download_mbps"] == 80.0
        assert calls["count"] == 2


def test_scan_endpoint_timeout_returns_504(client):
    async def hanging_scan(*_args, **_kwargs):
        raise asyncio.TimeoutError()

    with patch("app.main.scan_target_ports", side_effect=hanging_scan):
        response = client.get("/api/scan?ip=127.0.0.1&ports=80")
        assert response.status_code == 504
        assert response.json()["detail"] == "Port scan timed out."
