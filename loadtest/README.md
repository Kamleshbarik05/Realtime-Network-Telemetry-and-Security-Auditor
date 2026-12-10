# Load Testing (Locust)

This folder tests both the FastAPI REST endpoints and the `/ws/telemetry` WebSocket stream under concurrent load using [Locust](https://locust.io/).

## 1. Install Dependencies

From the repository root (using a virtual environment or dedicated env):

```powershell
pip install -r loadtest/requirements.txt
```

## 2. Start the Backend Under Test

In a separate terminal:

```powershell
cd D:\Realtime-Network-Telemetry-and-Security-Auditor\backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## 3. Run Headless & Save CSV Reports

Run 50 concurrent users (ramp rate 10 users/sec) for 60 seconds and write CSV artifacts (`stats`, `stats_history`, `failures`, `exceptions`) into `loadtest/results/`:

```powershell
cd D:\Realtime-Network-Telemetry-and-Security-Auditor
New-Item -ItemType Directory -Force -Path loadtest/results | Out-Null

locust -f loadtest/locustfile.py `
  --host http://127.0.0.1:8000 `
  --headless `
  -u 50 -r 10 -t 60s `
  --csv=loadtest/results/baseline `
  --csv-full-history
```

Optional: include `GET /api/scan?ip=127.0.0.1&ports=80,443` in the mix:

```powershell
$env:LOADTEST_INCLUDE_SCAN = "true"
$env:LOADTEST_API_TOKEN = "your-token-if-enabled"
```

*(Note: `POST /api/speedtest` is intentionally excluded from load generation so automated runs do not flood external Speedtest.net servers.)*

## 4. Finding the Degradation Point (Step-Load Runs)

Run escalating user counts against the same command (`-u 25`, `-u 50`, `-u 100`, `-u 200`, changing `--csv=loadtest/results/u100` etc.) and compare `loadtest/results/*_stats.csv`:

| Metric (CSV Column) | What to Watch | Healthy vs. Degraded Signal |
|---|---|---|
| **Requests/sec** (`Requests/s`) | Throughput scaling as `-u` increases | Healthy: scales linearly with users. Degraded: flattens out or drops while users increase (saturation point). |
| **p50 / Median** (`50%`) | Typical request latency | Should stay low and stable (e.g., `< 20 ms` for local SQLite reads; `~2000 ms` on `WS recv` because the backend pushes every 2 seconds). |
| **p95 & p99** (`95%`, `99%`) | Tail latency under contention | Watch for a knee where `p95`/`p99` jump sharply (2x-10x above `p50`), indicating event-loop blocking (`ping_host`/`get_bandwidth_usage` in `telemetry_background_loop`) or SQLite write lock contention. |
| **Error Rate** (`Failure Count / Request Count`) | Non-2xx HTTP responses, timeouts, or dropped WS sockets | Target `0%` (`< 1%` under peak). Spikes in `5s` timeouts or `ConnectionResetError` mark the exact load ceiling. |

### Interpreting `WS recv /ws/telemetry` Latency
Because `telemetry_background_loop` pushes frames on an `asyncio.sleep(2)` cadence (plus blocking collection time), each `WS recv` wait time reflects the **push interval** rather than HTTP request processing time. Use `WS connect /ws/telemetry` for handshake latency and `Failure Count` on `WS recv` to detect dropped WebSocket connections.
