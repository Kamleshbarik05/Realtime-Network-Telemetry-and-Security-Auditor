import time
import socket
from typing import Dict, List, Optional, Tuple


def calculate_jitter(latencies: List[float]) -> float:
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
    The third value represents connection failure percentage,
    not ICMP packet loss.
    """
    latencies = []
    failed_connections = 0

    for _ in range(count):
        start = time.perf_counter()

        try:
            with socket.create_connection(
                (host, 443),
                timeout=timeout
            ):
                elapsed = (time.perf_counter() - start) * 1000
                latencies.append(elapsed)

        except (OSError, TimeoutError):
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


def run_traceroute(host: str = "8.8.8.8", max_hops: int = 20) -> List[Dict]:
    return [
        {"hop": i, "ip": "*", "rtt_ms": None}
        for i in range(1, max_hops + 1)
    ]
