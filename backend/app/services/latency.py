```python
import time
import socket
from typing import Dict, List, Optional, Tuple

from .resilience import retry_sync


def tcp_probe(
    host: str,
    timeout: float = 1.0,
) -> Optional[float]:
    """
    Measure TCP connection time to port 443.
    Returns latency in seconds, or None if connection fails.
    """
    start = time.perf_counter()

    try:
        with socket.create_connection(
            (host, 443),
            timeout=timeout,
        ):
            return time.perf_counter() - start

    except (OSError, TimeoutError):
        return None


def ping_with_retry(
    host: str,
    timeout: float = 1.0,
    retries: int = 2,
    base_delay: float = 0.1,
) -> Optional[float]:
    """
    Compatibility function for existing tests.
    Measures TCP connection latency in seconds.
    """
    return retry_sync(
        lambda: tcp_probe(host, timeout),
        retries=retries,
        base_delay=base_delay,
        retry_exceptions=(OSError, TimeoutError),
    )


def calculate_jitter(latencies: List[float]) -> float:
    """
    Calculate average absolute difference between consecutive latencies.
    Values are in milliseconds.
    """
    if len(latencies) < 2:
        return 0.0

    diffs = [
        abs(latencies[i] - latencies[i - 1])
        for i in range(1, len(latencies))
    ]

    return sum(diffs) / len(diffs)


def ping_host(
    host: str = "1.1.1.1",
    count: int = 5,
    timeout: float = 2.0,
    retries: int = 0,
) -> Tuple[Optional[float], Optional[float], float]:
    """
    Measures TCP connection latency to port 443.

    Returns:
        average_latency_ms,
        jitter_ms,
        connection_failure_percentage

    Note: The third value is TCP connection failure percentage,
    not ICMP packet loss.
    """
    if count <= 0:
        raise ValueError("count must be greater than zero")

    latencies = []
    failed_connections = 0

    for _ in range(count):
        try:
            if retries > 0:
                response_time = ping_with_retry(
                    host,
                    timeout=timeout,
                    retries=retries,
                )
            else:
                response_time = tcp_probe(host, timeout)

            if response_time is not None:
                latencies.append(response_time * 1000)
            else:
                failed_connections += 1

        except Exception:
            failed_connections += 1

        time.sleep(0.1)

    failure_pct = (failed_connections / count) * 100

    if not latencies:
        return None, None, round(failure_pct, 2)

    average = sum(latencies) / len(latencies)
    jitter = calculate_jitter(latencies)

    return (
        round(average, 2),
        round(jitter, 2),
        round(failure_pct, 2),
    )


def run_traceroute(
    host: str = "8.8.8.8",
    max_hops: int = 20,
) -> List[Dict]:
    """
    Traceroute is unavailable through this TCP-only implementation.
    Returns placeholder hop entries.
    """
    return [
        {"hop": i, "ip": "*", "rtt_ms": None}
        for i in range(1, max_hops + 1)
    ]
```
