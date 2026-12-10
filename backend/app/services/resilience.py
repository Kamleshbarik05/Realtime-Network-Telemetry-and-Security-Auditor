# backend/app/services/resilience.py

import asyncio
import time
from typing import Awaitable, Callable, Optional, Tuple, Type, TypeVar
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

T = TypeVar("T")


def calculate_backoff(
    attempt: int,
    base_delay: float = 0.2,
    backoff_factor: float = 2.0,
    max_delay: float = 5.0,
) -> float:
    """Compute capped exponential backoff delay for a zero-indexed retry attempt."""
    return min(max_delay, base_delay * (backoff_factor ** attempt))


def retry_sync(
    func: Callable[[], T],
    *,
    retries: int = 3,
    base_delay: float = 0.2,
    backoff_factor: float = 2.0,
    max_delay: float = 5.0,
    retry_exceptions: Tuple[Type[BaseException], ...] = (Exception,),
    on_retry: Optional[Callable[[int, BaseException], None]] = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> T:
    """Execute a synchronous callable with exponential backoff retries."""
    attempt = 0
    while True:
        try:
            return func()
        except retry_exceptions as exc:
            if attempt >= retries:
                raise
            if on_retry is not None:
                on_retry(attempt, exc)
            delay = calculate_backoff(attempt, base_delay, backoff_factor, max_delay)
            sleep_fn(delay)
            attempt += 1


async def retry_async(
    coro_factory: Callable[[], Awaitable[T]],
    *,
    retries: int = 3,
    base_delay: float = 0.2,
    backoff_factor: float = 2.0,
    max_delay: float = 5.0,
    timeout: Optional[float] = None,
    retry_exceptions: Tuple[Type[BaseException], ...] = (Exception,),
    on_retry: Optional[Callable[[int, BaseException], None]] = None,
    sleep_fn: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> T:
    """Execute an async factory with per-attempt timeout and exponential backoff."""
    attempt = 0
    while True:
        try:
            coro = coro_factory()
            if timeout is not None:
                return await asyncio.wait_for(coro, timeout=timeout)
            return await coro
        except retry_exceptions as exc:
            if attempt >= retries:
                raise
            if on_retry is not None:
                on_retry(attempt, exc)
            delay = calculate_backoff(attempt, base_delay, backoff_factor, max_delay)
            await sleep_fn(delay)
            attempt += 1


def commit_with_retry(
    db: Session,
    *,
    retries: int = 3,
    base_delay: float = 0.05,
    backoff_factor: float = 2.0,
    max_delay: float = 1.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> None:
    """Commit a SQLAlchemy session, rolling back and retrying on transient OperationalError."""
    try:
        retry_sync(
            db.commit,
            retries=retries,
            base_delay=base_delay,
            backoff_factor=backoff_factor,
            max_delay=max_delay,
            retry_exceptions=(OperationalError,),
            on_retry=lambda _attempt, _exc: db.rollback(),
            sleep_fn=sleep_fn,
        )
    except OperationalError:
        db.rollback()
        raise
