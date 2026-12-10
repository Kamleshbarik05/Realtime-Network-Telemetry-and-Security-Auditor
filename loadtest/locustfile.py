import json
import os
import time
from urllib.parse import quote

import websocket
from locust import HttpUser, User, between, task


def _build_ws_url(base_host: str) -> str:
    """Convert an HTTP(S) base host string into a WS(S) /ws/telemetry URL."""
    host = base_host.rstrip("/")
    if host.startswith("https://"):
        return "wss://" + host[len("https://"):] + "/ws/telemetry"
    if host.startswith("http://"):
        return "ws://" + host[len("http://"):] + "/ws/telemetry"
    return f"ws://{host}/ws/telemetry"


class TelemetryRestUser(HttpUser):
    """Simulates dashboard users polling REST endpoints."""

    wait_time = between(0.2, 1.0)
    weight = 3

    @task(4)
    def get_latency_history(self):
        self.client.get("/api/history/latency?limit=50", name="GET /api/history/latency", timeout=5)

    @task(3)
    def get_alerts(self):
        self.client.get("/api/alerts?limit=20", name="GET /api/alerts", timeout=5)

    @task(2)
    def get_speedtest_history(self):
        self.client.get("/api/history/speedtest?limit=10", name="GET /api/history/speedtest", timeout=5)

    @task(2)
    def get_sniffer_stats(self):
        self.client.get("/api/sniffer/stats", name="GET /api/sniffer/stats", timeout=5)

    @task(2)
    def get_metrics(self):
        self.client.get("/metrics", name="GET /metrics", timeout=5)

    @task(1)
    def optional_port_scan(self):
        if os.getenv("LOADTEST_INCLUDE_SCAN", "").lower() != "true":
            return
        token = os.getenv("LOADTEST_API_TOKEN", "")
        query = "/api/scan?ip=127.0.0.1&ports=80,443"
        if token:
            query += f"&token={quote(token)}"
        self.client.get(query, name="GET /api/scan", timeout=10)


class WebSocketTelemetryUser(User):
    """Simulates live dashboard clients connected to /ws/telemetry."""

    wait_time = between(1.0, 2.5)
    weight = 1

    def on_start(self):
        self.ws = None
        base_host = self.host or self.environment.host or "http://127.0.0.1:8000"
        self.ws_url = _build_ws_url(base_host)
        self._connect()

    def _connect(self):
        start = time.perf_counter()
        try:
            self.ws = websocket.create_connection(self.ws_url, timeout=5)
            elapsed_ms = (time.perf_counter() - start) * 1000
            self.environment.events.request.fire(
                request_type="WS",
                name="WS connect /ws/telemetry",
                response_time=elapsed_ms,
                response_length=0,
                exception=None,
            )
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            self.ws = None
            self.environment.events.request.fire(
                request_type="WS",
                name="WS connect /ws/telemetry",
                response_time=elapsed_ms,
                response_length=0,
                exception=exc,
            )

    @task
    def receive_telemetry_frame(self):
        if self.ws is None:
            self._connect()
            return

        start = time.perf_counter()
        try:
            raw_message = self.ws.recv()
            payload = json.loads(raw_message)
            if "timestamp" not in payload:
                raise ValueError("Missing 'timestamp' key in telemetry payload")
            elapsed_ms = (time.perf_counter() - start) * 1000
            self.environment.events.request.fire(
                request_type="WS",
                name="WS recv /ws/telemetry",
                response_time=elapsed_ms,
                response_length=len(raw_message),
                exception=None,
            )
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            self.environment.events.request.fire(
                request_type="WS",
                name="WS recv /ws/telemetry",
                response_time=elapsed_ms,
                response_length=0,
                exception=exc,
            )
            try:
                self.ws.close()
            except Exception:
                pass
            self.ws = None

    def on_stop(self):
        if self.ws is not None:
            try:
                self.ws.close()
            except Exception:
                pass
            self.ws = None
