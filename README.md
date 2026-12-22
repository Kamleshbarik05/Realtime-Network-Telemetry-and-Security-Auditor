# Real-time Network Telemetry & Security Auditor

A full-stack network diagnostics, host telemetry, and security auditing platform combining an asynchronous FastAPI backend, threaded Scapy packet metadata capture, bounded-concurrency TCP port auditing, a React + TypeScript real-time dashboard, and declarative AWS/Kubernetes infrastructure.

[![CI/CD Pipeline](https://github.com/Kamleshbarik05/Realtime-Network-Telemetry-and-Security-Auditor/actions/workflows/ci.yml/badge.svg)](https://github.com/Kamleshbarik05/Realtime-Network-Telemetry-and-Security-Auditor/actions/workflows/ci.yml)
![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)
![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-6.x-3178C6?logo=typescript&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Multi--Container-2496ED?logo=docker&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-%3E%3D1.5-844FBA?logo=terraform&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-S3%20%7C%20CloudFront%20%7C%20EC2-232F3E?logo=amazonaws&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

---

## 2. Live Demo

* **AWS CloudFront (S3 Static Origin):** [https://d1eds33nsxdon1.cloudfront.net/](https://d1eds33nsxdon1.cloudfront.net/)
* **Azure Static Website (Blob Storage `$web`):** [https://telemetrykamlesh05.z29.web.core.windows.net/](https://telemetrykamlesh05.z29.web.core.windows.net/)
* **GitHub Actions CI/CD:** [Workflow Runs](https://github.com/Kamleshbarik05/Realtime-Network-Telemetry-and-Security-Auditor/actions)

> **Deployment Note:** The static React frontend is hosted on AWS CloudFront/S3 and Azure Blob Storage static website hosting, configured via [`frontend/.env.production`](frontend/.env.production) (`VITE_BACKEND_IP=telemetry-kamlesh.duckdns.org`) to communicate with the FastAPI backend over HTTPS/WSS.

---

## 3. Overview

Monitoring distributed services and host networks frequently separates performance observability from security auditing: standard HTTP polling misses short-lived latency and packet-loss spikes, while unconstrained port scanners risk exhausting OS file descriptors or requiring full root privileges in containers.

This platform consolidates **live network telemetry**, **traffic metadata analysis**, **on-demand TCP port exposure auditing**, and **persistent historical diagnostics** into a single codebase:

* **Live Network Health Monitoring:** Tracks ICMP RTT latency, RFC 1889 jitter, packet loss percentage, and per-NIC download/upload rates (`kbps`).
* **Host Resource Telemetry:** Collects CPU utilization, memory consumption, and root filesystem capacity via `psutil`.
* **Real-Time Protocol Traffic Analysis:** Captures Layer 2/3/4 packet headers in a dedicated daemon thread via Scapy (`store=0`) to aggregate protocol distribution (`TCP`, `UDP`, `DNS`, `ICMP`, `ARP`) and top talker IPs by byte volume.
* **Asynchronous TCP Port Exposure Auditing:** Scans target IP ports concurrently using `asyncio.open_connection` capped by `asyncio.Semaphore(100)`.
* **Bandwidth Speed Testing:** Offloads blocking `speedtest-cli` execution via `asyncio.to_thread` with per-attempt timeouts and exponential backoff retries.
* **Historical Persistence & Alerting:** Stores latency history, speed tests, and threshold alerts (`WARNING` / `CRITICAL`) in SQLite via SQLAlchemy, with automated 12-hour/3-day pruning and retry-protected commits.
* **Cloud & Container Infrastructure:** Includes Dockerfiles, hardened Kubernetes manifests (`NetworkPolicy`, `runAsNonRoot`, liveness/readiness probes), Prometheus alert rules, Locust load tests, an operational runbook, and modular Terraform IaC for AWS S3/CloudFront.

---

## 4. Key Features

* **Real-Time WebSocket Streaming:** Full-duplex `/ws/telemetry` stream broadcasting unified JSON telemetry payloads to connected React dashboard clients on a 2-second sleep cycle.
* **Extensible Pipeline (Strategy + Observer):** `TelemetrySource` collectors (`CPUTelemetry`, `NetworkTelemetry`, `DiskTelemetry`) and `TelemetryObserver` subscribers (`WebSocketBroadcaster`) decouple metric gathering from client delivery.
* **Bounded-Concurrency Port Scanner:** Prevents `OSError: [Errno 24] Too many open files` during multi-thousand-port scans using an `asyncio.Semaphore(100)` concurrency cap and bounded teardown timeouts.
* **Resiliency Primitives:** Capped exponential backoff retries (`retry_sync`, `retry_async`, `commit_with_retry`), SQLite busy-lock timeouts (`10s`), and explicit HTTP `504` timeout guards on `/api/scan` and `/api/speedtest`.
* **Health Probes & Operations Readiness:** Dedicated `GET /health` endpoint checking SQLite connectivity (`SELECT 1`) and background loop state, wired to Kubernetes probes and a CI smoke gate.
* **Reproducible Load & Benchmark Harnesses:** Includes [`backend/port_scan_benchmark_v2.py`](backend/port_scan_benchmark_v2.py), [`backend/telemetry_benchmark.py`](backend/telemetry_benchmark.py), and a mixed REST + WebSocket Locust suite in [`loadtest/locustfile.py`](loadtest/locustfile.py).

---

## 5. Screenshots

Live UI previews are served on the [CloudFront deployment](https://d1eds33nsxdon1.cloudfront.net/) and [Azure deployment](https://telemetrykamlesh05.z29.web.core.windows.net/). No static image files are currently checked into the repository; the React dashboard ([`frontend/src/App.tsx`](frontend/src/App.tsx)) renders six primary panels in a dark glassmorphic grid:

1. **Ping Diagnostics, NIC Throughput & Packet Metadata Cards:** Displays live RTT (`ms`), RFC 1889 jitter, packet loss `%`, download/upload rates (`kbps`/`Mbps`), and captured packet/byte totals.
2. **Real-Time Latency (RTT) Line Chart:** Sliding 20-point `Chart.js` area line graph updated on every WebSocket frame.
3. **Traffic Distribution Doughnut Chart:** Live breakdown of captured packet bytes by protocol (`TCP`, `UDP`, `DNS`, `ICMP`, `ARP`).
4. **System Alerts & Active Interfaces (NICs) Table:** Streams triggered threshold alerts and per-interface Rx/Tx packet, byte, error, and drop counters.
5. **Asynchronous Security Port Auditor:** Interactive target IP and port-list runner calling `GET /api/scan` and displaying Open/Closed status, service guesses, and TCP handshake RTT.
6. **Speedtest Engine:** Triggers `POST /api/speedtest` and displays recent historical download/upload/ping runs from `GET /api/history/speedtest`.

---

## 6. System Architecture

### Application Component Architecture

```mermaid
flowchart TD
    UI["React 19 + TypeScript Dashboard (Vite)"] -->|REST API and WebSocket| API["FastAPI Backend (Uvicorn ASGI)"]

    subgraph Backend["FastAPI Application (backend/app/main.py)"]
        API --> CORS["CustomCORSMiddleware (WS Bypass + HTTP CORS)"]
        CORS --> TP["TelemetryPipeline (Strategy Context & Subject)"]
        TP --> CPU["CPUTelemetry (psutil CPU/RAM)"]
        TP --> NET["NetworkTelemetry (ping3 + psutil NICs)"]
        TP --> DISK["DiskTelemetry (psutil Disk)"]

        API --> SCAN["Async Port Scanner (asyncio.Semaphore 100)"]
        API --> SNIFF["PacketSniffer (Scapy Background Thread)"]
        API --> SPEED["Speedtest Service (asyncio.to_thread + retry_async)"]
        API --> ALERT["Threshold Alert Evaluator"]
        API --> DB_LAYER["SQLAlchemy ORM + commit_with_retry"]
        TP --> OBS["WebSocketBroadcaster (Observer)"]
        OBS --> WSM["ConnectionManager (/ws/telemetry)"]
    end

    DB_LAYER --> SQLITE[("SQLite (network_analyzer.db)")]
    WSM -->|Full-Duplex JSON Frames| UI
```

### Deployment & Infrastructure Architecture

```mermaid
flowchart LR
    subgraph Frontend_Hosting["Static Frontend Hosting"]
        S3["AWS S3 Bucket"] --> CF["AWS CloudFront (HTTPS Edge)"]
        AZ["Azure Blob Storage ($web Static Site)"]
    end

    subgraph Backend_Hosting["Backend Compute (AWS EC2 / Container)"]
        NGINX["Nginx Reverse Proxy (TLS Termination)"] --> UVICORN["Uvicorn / FastAPI Service (:8000)"]
        UVICORN --> BG["Background Telemetry & Scapy Thread"]
        UVICORN --> LOCALDB[("Local SQLite File")]
    end

    subgraph IaC_and_Orchestration["IaC, Containers & Manifests"]
        TF["Terraform (infra/terraform) -> S3 + CloudFront + OAC"]
        DOCKER["Dockerfiles (backend + frontend)"]
        K8S["Kubernetes Manifests (k8s/ Deployments, Probes, NetworkPolicy)"]
    end

    CF -->|HTTPS / WSS| NGINX
    AZ -->|HTTPS / WSS| NGINX
    TF -.->|Provisions| S3
    TF -.->|Provisions| CF
```

### Major Components

* **Frontend (`frontend/src/App.tsx`):** Single-page React 19 TypeScript application built with Vite and `react-chartjs-2`. Dynamically selects `http`/`ws` or `https`/`wss` from `window.location.protocol` and `VITE_BACKEND_IP`.
* **ASGI Middleware (`CustomCORSMiddleware`):** Inspects `scope["type"]`; passes `websocket` connections directly to the router while delegating `http` requests to Starlette's `CORSMiddleware`.
* **Telemetry Pipeline (`backend/app/services/telemetry_pipeline.py`):** Coordinates `TelemetrySource` collectors and notifies registered `TelemetryObserver` instances.
* **Port Scanner (`backend/app/services/scanner.py`):** Non-blocking TCP connect scanner using `asyncio.open_connection`, `asyncio.wait_for`, and `asyncio.Semaphore(100)`.
* **Packet Sniffer (`backend/app/services/sniffer.py`):** Background `threading.Thread` running Scapy `sniff(store=0)` with a `threading.Lock` protecting protocol and host counters.
* **Persistence (`backend/app/database.py`, `models.py`, `resilience.py`):** SQLAlchemy ORM backed by SQLite with `timeout=10.0`, `commit_with_retry`, and automatic pruning of aged rows.

---

## 7. Telemetry Data Flow

The flow below reflects the exact runtime execution model, distinguishing asynchronous `asyncio` steps from synchronous blocking work on the event loop and dedicated background threads:

```mermaid
flowchart TD
    S1["1. FastAPI Startup Event (@app.on_event startup)"] --> S2["2. Register WebSocketBroadcaster & Spawn telemetry_background_loop"]
    S1 --> S3["3. Spawn PacketSniffer Daemon Thread (threading.Thread)"]

    subgraph Loop["Every Cycle: 2s asyncio.sleep + Collection Time"]
        S2 --> S4["4. pipeline.collect() (Runs synchronously on event loop)"]
        S4 --> S4a["CPUTelemetry: psutil.cpu_percent(interval=None)"]
        S4 --> S4b["NetworkTelemetry: ping_host (blocking ping3 + 0.1s sleep) & get_bandwidth_usage (blocking 1.0s sleep)"]
        S4 --> S4c["DiskTelemetry: psutil.disk_usage('/')"]
        S4a & S4b & S4c --> S5["5. Snapshot global_sniffer.get_statistics() (threading.Lock)"]
        S5 --> S6["6. Persist HistoricalLatency & Evaluate Latency/Loss Alerts (commit_with_retry)"]
        S6 --> S7["7. Prune Latency > 12h & Alerts > 3d"]
        S7 --> S8["8. Assemble JSON Payload & Notify Observers (await pipeline.notify_observers)"]
        S8 --> S9["9. WebSocketBroadcaster -> ConnectionManager.broadcast()"]
    end

    S3 -->|Packet Callback with Lock| S5
    S9 -->|WS Frame over TCP| S10["10. React ws.onmessage -> JSON.parse() & State Update"]
    S10 --> S11["11. Chart.js Re-renders Sliding 20-Point Graph & Tables"]
```

> **Concurrency Accuracy Note:** While the WebSocket server, port scanner, and loop scheduling run on `asyncio`, `pipeline.collect()` in [`backend/app/main.py`](backend/app/main.py#L133) currently invokes synchronous functions (`ping_host` and `get_bandwidth_usage(interval=1.0)`, which calls `time.sleep(1.0)`) directly on the event loop. Only `PacketSniffer` (`threading.Thread`) and `run_speedtest_async` (`asyncio.to_thread`) execute off the main event loop.

---

## 8. Core Engineering Design

### Real-Time Telemetry

`startup_event()` registers a `WebSocketBroadcaster` observer and launches `telemetry_background_loop()` as an `asyncio` task. On each iteration, the loop collects metrics, writes a `HistoricalLatency` row, evaluates alert thresholds (`LATENCY_WARNING_THRESHOLD_MS` default `120.0` ms, `PACKET_LOSS_CRITICAL_THRESHOLD_PCT` default `10.0%`), broadcasts the consolidated JSON frame to all sockets in `ConnectionManager.active_connections`, and sleeps with `await asyncio.sleep(2)`. Disconnected sockets that raise exceptions during `send_text()` are removed immediately inside `ConnectionManager.broadcast()`.

### Strategy Pattern

[`backend/app/services/telemetry_pipeline.py`](backend/app/services/telemetry_pipeline.py) defines an abstract `TelemetrySource(ABC)` base class requiring `collect() -> Dict`. Three concrete strategies encapsulate independent collection logic:
* `CPUTelemetry` — `psutil.cpu_percent(interval=None)` and `psutil.virtual_memory().percent`.
* `NetworkTelemetry` — `ping_host(target_host, count=3, timeout=1.0, retries=2)` and `get_bandwidth_usage(interval=1.0)`.
* `DiskTelemetry` — `psutil.disk_usage('/')` utilization and free GB with fallback defaults on error.

`TelemetryPipeline.collect()` iterates over injected sources and merges their dictionaries, isolating failures per source with a `try/except` block so one failing collector does not crash the pipeline.

### Observer Pattern

```text
TelemetryPipeline (Subject)
   │  notify_observers(payload)
   ▼
TelemetryObserver (ABC) ──▶ WebSocketBroadcaster.on_update(data)
                                  │
                                  ▼
                            ConnectionManager.broadcast(data)
```

`TelemetryPipeline` maintains a list of `TelemetryObserver` instances via `register_observer()` and `remove_observer()`. `WebSocketBroadcaster` implements `async def on_update(self, data: Dict)`, keeping telemetry gathering decoupled from WebSocket transport.

### Asynchronous Port Scanner

[`backend/app/services/scanner.py`](backend/app/services/scanner.py) audits TCP ports using `asyncio.open_connection(ip, port)` wrapped in `asyncio.wait_for(..., timeout=1.0)`:
* **Open:** TCP 3-way handshake succeeds; RTT is measured in ms and `writer.close()` / `writer.wait_closed()` are called with a bounded `1.0s` close timeout.
* **Closed / Filtered:** `ConnectionRefusedError`, `asyncio.TimeoutError`, or `OSError` is caught and mapped to `status: "Closed"`.
* **Bounded Concurrency (`asyncio.Semaphore(100)`):** Launching thousands of unconstrained `open_connection` coroutines exhausts OS file descriptors (`OSError: [Errno 24] Too many open files`) and can break active WebSockets and SQLite handles. The semaphore caps concurrent sockets at 100 (configurable via `max_concurrency`) while avoiding batch-level head-of-line stalls.
* **Service Identification:** Maps well-known ports (`21` FTP through `8080` HTTP-ALT) via `COMMON_PORTS` lookup (not banner grabbing).

### Packet Sniffing

[`backend/app/services/sniffer.py`](backend/app/services/sniffer.py) wraps Scapy's blocking `sniff(prn=self._packet_callback, store=0, stop_filter=...)` in a daemon `threading.Thread`:
* `store=0` discards packets immediately after `_packet_callback` finishes so RAM does not grow unboundedly.
* A `threading.Lock` synchronizes updates to `total_packets`, `total_bytes`, `protocol_counts`, `protocol_bytes`, and `top_ips` against `get_statistics()` snapshots read by the FastAPI thread.
* **Scope Clarification:** Although the frontend UI labels this panel *"Deep Packet Inspection"*, `PacketSniffer` performs **packet header and traffic metadata classification only** (`IP`, `TCP`/`UDP` port `53` for `DNS`, `ICMP`, `ARP`, and frame lengths). It does **not** inspect application payloads or perform signature-based intrusion detection.

### Database and Historical Telemetry

[`backend/app/models.py`](backend/app/models.py) defines three SQLAlchemy models (`HistoricalLatency`, `SpeedTestResult`, `SystemAlert`).
* **Retention Pruning:** Each telemetry cycle deletes `HistoricalLatency` rows older than 12 hours and `SystemAlert` rows older than 3 days.
* **Transactional Resilience:** [`backend/app/database.py`](backend/app/database.py) sets SQLite `timeout=10.0` alongside `check_same_thread=False`. [`backend/app/services/resilience.py`](backend/app/services/resilience.py) provides `commit_with_retry()`, retrying `db.commit()` up to 3 times with exponential backoff and calling `db.rollback()` on SQLAlchemy `OperationalError` lock contention.
* **Batching Behavior:** [`backend/telemetry_benchmark.py`](backend/telemetry_benchmark.py) benchmarks committing 100 `HistoricalLatency` records sequentially vs. in a single SQLAlchemy transaction (avoiding repeated SQLite `fsync()` stalls). In runtime operation, `telemetry_background_loop()` executes 1–3 commits per 2s cycle depending on whether alerts or pruning delete rows.

### WebSocket Resilience

* **Implemented in Frontend ([`frontend/src/App.tsx`](frontend/src/App.tsx#L94-L98)):** `ws.onclose` sets `isConnected` to `false` and schedules `setTimeout(connectWS, 3000)` — a **fixed 3-second reconnect delay**. *(Note: although an inline comment says `Exponential reconnect`, the frontend currently uses a fixed 3,000 ms timer; exponential backoff logic `min(max_delay, base * 2^attempt)` is implemented in backend `resilience.py` for retries and tested via `ReconnectHandler` in `tests/test_main.py`.)*

---

## 9. Performance Benchmarks

The table below distinguishes **freshly measured results** (observed directly during verification in this environment) from **previously reported results** (from scripts not re-executed in this pass).

| Component & Test | Script / Command | Environment & Configuration | Measured Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Locust Mixed Load Test (REST + WS)** | `locust -f loadtest/locustfile.py --headless -u 50 -r 10 -t 60s` | Local Windows 11, Python 3.11.9, Uvicorn `127.0.0.1:8000` (`37` REST + `13` WS users, `/api/scan` & `/api/speedtest` excluded) | **`2,046` requests**, **`0` failures (`0.00%`)**, **`38.20 req/s`** aggregated; Aggregated `p50` = **`16 ms`**, `p95` = **`1,900 ms`**, `p99` = **`2,400 ms`** | **Measured** |
| **Locust REST Endpoints Breakdown** | Same Locust run (`loadtest/results/baseline_stats.csv`) | `GET /api/alerts`, `/api/history/latency`, `/api/history/speedtest`, `/api/sniffer/stats`, `/metrics` | `p50` = **`7–17 ms`**, `p95` = **`1,500–1,700 ms`**, `p99` = **`1,600–1,900 ms`** (tail latency driven by synchronous `pipeline.collect()` blocking the event loop) | **Measured** |
| **Locust WebSocket Stream** | Same Locust run (`WS connect` / `WS recv`) | `/ws/telemetry` (`13` connections, `179` received frames) | `WS connect` `p50` = **`650 ms`** (`p95` = `1,500 ms`); `WS recv` `p50` = **`1,900 ms`**, `p95` = **`3,000 ms`**, `p99` = **`3,460 ms`** | **Measured** |
| **Backend Automated Test Suite** | `pytest --cov=app --cov-report=term-missing tests/` | Windows 11, Python 3.11.9, in-memory SQLite + mocked I/O (`32` tests) | **`32 passed in 4.06s`**, **`86%` coverage** (`579` statements, `83` missed) | **Measured** |
| **Port Scanner Throughput** | [`backend/port_scan_benchmark_v2.py`](backend/port_scan_benchmark_v2.py) | `127.0.0.1`, ports `1–5000` (`5` runs, `time.perf_counter()`, `asyncio.Semaphore(100)`) | `98.2 ports/sec` median (`5,000` ports in `50.9 s`) | **Previously Reported** |
| **SQLite Write Latency (Seq vs. Bulk)** | [`backend/telemetry_benchmark.py`](backend/telemetry_benchmark.py#L88-L145) | `100` `HistoricalLatency` records to local SQLite (`time.time()`) | `8.26 ms/record` sequential vs. `0.20 ms/record` single transaction (`~41.3x`, cited as `42x` in prior README) | **Previously Reported** |
| **WebSocket Refresh Cycle** | [`backend/telemetry_benchmark.py`](backend/telemetry_benchmark.py#L51-L80) | Localhost `ws://127.0.0.1:8000/ws/telemetry` (`3` frames) | `~3.5 s` end-to-end cycle / `< 100 ms` frame delivery after collection | **Previously Reported** |

> **Why `p95` REST latency reached `1.5–1.7 s` in Locust:** When REST requests hit FastAPI during the `asyncio.sleep(2)` idle window, they resolved in `7–17 ms` (`p50`). Requests arriving during synchronous `pipeline.collect()` queued behind blocking `time.sleep(1.0)` + `ping_host` calls (~`1.3–1.6 s`).

---

## 10. Security Architecture and STRIDE

> **Authorization & Hardening Disclaimer:** This platform is **not** OWASP-certified or fully hardened for multi-tenant internet exposure without perimeter controls. Use the TCP port scanner (`GET /api/scan`) and packet sniffer **only on systems and networks you own or have explicit authorization to audit**.

### Implemented Controls & Verified Behavior

* **Optional Token Gate (`API_SECURITY_TOKEN`):** `verify_api_token` in [`backend/app/main.py`](backend/app/main.py#L48-L50) protects `POST /api/speedtest` and `GET /api/scan` via the `?token=` query parameter. If `API_SECURITY_TOKEN` is unset, those endpoints accept unauthenticated requests.
* **CORS & WebSocket Upgrade Handling:** `CustomCORSMiddleware` ([`backend/app/main.py`](backend/app/main.py#L80-L98)) checks `scope["type"] == "websocket"` so WebSocket upgrades are not rejected by CORS middleware, and routes HTTP requests through Starlette `CORSMiddleware`. **Disclosure:** HTTP CORS is currently configured with **`allow_origins=["*"]`**, `allow_credentials=True`, `allow_methods=["*"]`, and `allow_headers=["*"]` — it is permissive, not restricted to an origin allowlist.
* **Bounded Scanner Concurrency:** `asyncio.Semaphore(100)` plus `timeout=1.0` per socket and `60.0s` overall route timeout (`HTTP 504`) limit local FD consumption during scans.
* **TLS Termination Assumption:** The FastAPI container serves plain HTTP/WS on `:8000`; public deployments rely on Nginx (TLS via Certbot) or CloudFront/Azure edge termination for `https://` and `wss://`.
* **Container & Kubernetes Hardening:** Both [`k8s/backend-deployment.yaml`](k8s/backend-deployment.yaml) and [`k8s/frontend-deployment.yaml`](k8s/frontend-deployment.yaml) set `runAsNonRoot: true` (UID `1000` / `101`) and `allowPrivilegeEscalation: false`. [`backend/Dockerfile`](backend/Dockerfile) applies `setcap cap_net_raw+ep` to Python 3.11 and the backend pod requests `capabilities.add: ["NET_RAW"]`. [`k8s/network-policy.yaml`](k8s/network-policy.yaml) restricts backend TCP `:8000` ingress to `app: telemetry-frontend` pods.

### STRIDE Threat Model

| Category | Threat | Current Mitigation | Implementation / Config | Remaining Limitations |
| :--- | :--- | :--- | :--- | :--- |
| **Spoofing** | Unauthorized caller triggers port scans or speed tests. | Optional shared secret token validation (`verify_api_token`). | `backend/app/main.py:48-50`, `323`, `351` | Token is optional (disabled if env var unset) and passed in query string (visible in HTTP logs). No auth on `/ws/telemetry`, `/metrics`, or `/api/history/*`. |
| **Tampering** | On-path modification of telemetry frames or REST payloads. | External TLS termination (`HTTPS` / `WSS`) via Nginx / CloudFront. | Host Nginx config; `frontend/src/App.tsx:24-26` | Intra-host traffic between reverse proxy and Uvicorn `:8000` is unencrypted HTTP/WS; permissive CORS (`allow_origins=["*"]`) allows any web origin to invoke REST endpoints. |
| **Repudiation** | Caller denies initiating scans or threshold anomalies. | Persists timestamped `HistoricalLatency`, `SpeedTestResult`, and `SystemAlert` rows. | `backend/app/models.py`, `main.py` | Scan requests (`/api/scan`) are not persisted to an audit table or immutable external log sink; logs are purged after 12h/3d. |
| **Information Disclosure** | Leakage of internal errors, packet stats, or secrets. | `CustomCORSMiddleware` separates WS scope; GitLeaks/Semgrep run in CI; `k8s/secrets.yaml` injects env vars. | `.github/workflows/ci.yml:84-100`, `k8s/secrets.yaml` | `POST /api/speedtest` returns raw `str(e)` in `HTTP 500` detail (`main.py:341`); `k8s/secrets.yaml` contains placeholder token text; unauthenticated `/api/sniffer/stats` exposes local top-talker IPs. |
| **Denial of Service** | FD exhaustion from port scanning or DB lock/disk exhaustion. | `asyncio.Semaphore(100)`, `60s` scan timeout, `30s` speedtest timeout, `commit_with_retry`, 12h DB pruning. | `scanner.py`, `resilience.py`, `main.py:179-188,364` | No per-IP HTTP rate limiting (`429`); synchronous `pipeline.collect()` blocks event loop ~1.5s/cycle; `ws.onclose` uses a fixed 3s reconnect without backoff. |
| **Elevation of Privilege** | Container breakout or host network abuse via root/raw sockets. | Rootless pods (`runAsNonRoot: true`), `allowPrivilegeEscalation: false`, Linux `NET_RAW` capability scoping, K8s `NetworkPolicy`. | `backend/Dockerfile:14`, `k8s/backend-deployment.yaml`, `k8s/network-policy.yaml` | `NET_RAW` capability allows raw packet sniffing on the host/pod network namespace; managed serverless container runtimes (e.g., Azure Container Apps) disallow `NET_RAW`. |

---

## 11. Technology Stack

| Layer | Technologies Used (Verified in Repo) |
| :--- | :--- |
| **Backend** | Python 3.11, FastAPI (`>=0.115.0`), Uvicorn (`>=0.34.0`), `asyncio`, `websockets`, Scapy (`>=2.5.0`), `psutil` (`>=6.0.0`), `ping3` (`>=4.0.8`), `speedtest-cli` (`>=2.1.3`), Pydantic (`>=2.10.0`), SQLAlchemy (`>=2.0.30`), SQLite |
| **Frontend** | React (`^19.2.6`), TypeScript (`~6.0.2`), Vite (`^8.0.12`), Chart.js (`^4.5.1`), `react-chartjs-2` (`^5.3.1`), `lucide-react` (`^1.20.0`) |
| **Infrastructure & Deployment** | Docker, Kubernetes manifests (`apps/v1`, `networking.k8s.io/v1`, `monitoring.coreos.com/v1`), Terraform (`>=1.5.0`, `hashicorp/aws ~> 5.0`), AWS S3, AWS CloudFront, AWS EC2 (Nginx + Uvicorn), Azure Blob Storage Static Website |
| **Testing, Load & CI/CD** | `pytest` (`>=8.3.0`), `pytest-cov`, `pytest-asyncio`, Locust (`>=2.32.0`) + `websocket-client`, GitHub Actions, GitLeaks, Semgrep |

---

## 12. Repository Structure

```text
Realtime-Network-Telemetry-and-Security-Auditor/
├── .github/workflows/
│   └── ci.yml                          # Backend pytest + /health gate, frontend build, GitLeaks/Semgrep, PR Terraform checks
├── backend/
│   ├── Dockerfile                      # python:3.11-slim + iputils-ping + libcap2-bin (cap_net_raw+ep)
│   ├── requirements.txt                # Python runtime & test dependencies
│   ├── port_scan_benchmark_v2.py       # 5-run median benchmark across 5,000 localhost ports
│   ├── telemetry_benchmark.py          # Scanner, WebSocket RTT, and sequential vs. bulk SQLite benchmarks
│   ├── app/
│   │   ├── main.py                     # FastAPI app, middleware, /health, /metrics, REST & WS routes
│   │   ├── database.py                 # SQLAlchemy engine, SessionLocal, SQLite busy timeout=10.0
│   │   ├── models.py                   # HistoricalLatency, SpeedTestResult, SystemAlert tables
│   │   ├── schemas.py                  # Pydantic response/payload schemas
│   │   └── services/
│   │       ├── telemetry_pipeline.py   # Strategy (TelemetrySource) & Observer (TelemetryObserver) pipeline
│   │       ├── scanner.py              # Async TCP port scanner with Semaphore(100)
│   │       ├── sniffer.py              # Thread-safe Scapy PacketSniffer daemon
│   │       ├── latency.py              # ping3 latency/jitter/traceroute & ping_with_retry
│   │       ├── bandwidth.py            # psutil per-NIC throughput deltas
│   │       ├── speedtest.py            # Thread-offloaded speedtest with timeout & backoff retries
│   │       └── resilience.py           # Exponential backoff retry_sync, retry_async, commit_with_retry
│   └── tests/
│       ├── conftest.py                 # In-memory SQLite fixture & hardware/network service mocks
│       ├── test_main.py                # REST, WS, /health, CORS, scanner, bulk DB, and backoff tests
│       └── test_resilience.py          # Timeout, retry backoff, SQLite OperationalError, and 504 tests
├── frontend/
│   ├── Dockerfile                      # Node 20 build stage -> nginx:alpine runtime
│   ├── package.json                    # React 19, TypeScript, Vite, Chart.js, ESLint scripts
│   ├── .env.production                 # Production backend host (VITE_BACKEND_IP)
│   └── src/
│       ├── App.tsx                     # Dashboard UI, WebSocket client, REST handlers, Chart.js graphs
│       ├── App.css                     # Dark glassmorphism styles
│       └── main.tsx                    # React DOM entry point
├── infra/terraform/
│   ├── main.tf                         # Invokes reusable static_frontend module
│   ├── backend.tf                      # Remote S3 state + DynamoDB lock configuration
│   ├── providers.tf / variables.tf / outputs.tf / versions.tf
│   ├── terraform.tfvars.example        # Sample input variables
│   ├── README.md                       # S3/DynamoDB backend bootstrap & Terraform CLI guide
│   └── modules/static_frontend/        # S3 bucket, OAC, CloudFront distribution, scoped bucket policy
├── k8s/
│   ├── backend-deployment.yaml         # Rootless backend Deployment (probes, NET_RAW) & ClusterIP Service
│   ├── frontend-deployment.yaml        # Rootless frontend Deployment (probes) & NodePort Service (:30080)
│   ├── network-policy.yaml             # Ingress-only NetworkPolicy for backend :8000
│   ├── prometheus-alert-rules.yaml     # PrometheusRule alerts for target down, crash loops, /health probe
│   └── secrets.yaml                    # Sample Kubernetes Secret manifest (placeholder token)
├── loadtest/
│   ├── locustfile.py                   # Locust REST + WebSocket load test suite
│   ├── requirements.txt                # locust & websocket-client
│   └── README.md                       # Headless CSV execution & percentile interpretation guide
├── deploy_s3.ps1                       # PowerShell build & S3 static website upload script
├── RUNBOOK.md                          # Incident triage runbook (CrashLoop, Latency, Rollback, DB errors)
├── legacy/                             # Earlier legacy artifacts retained in repo
└── README.md
```

---

## 13. Installation and Local Development

### Prerequisites

* **Python:** `3.11` (tested on `3.11.9`, matching CI)
* **Node.js:** `20` (tested in CI) with `npm`
* **OS & Packet Capture Permissions:**
  * **Linux:** Grant raw socket privileges to Python for ICMP (`ping3`) and packet sniffing (`scapy`) via `sudo setcap cap_net_raw+ep $(which python3)`, or run with appropriate privileges.
  * **Windows:** Npcap must be installed for Scapy packet sniffing. If Npcap is in Admin-only mode, running Uvicorn in a non-admin terminal logs a `PacketSniffer` `OSError` in the background thread while all REST and `/ws/telemetry` endpoints continue operating normally.
* **Network Interfaces:** An active network interface and outbound ICMP reachability to `PING_TARGET_HOST` (default `8.8.8.8`) for live ping metrics.

### Backend Setup

```bash
git clone https://github.com/Kamleshbarik05/Realtime-Network-Telemetry-and-Security-Auditor.git
cd Realtime-Network-Telemetry-and-Security-Auditor/backend

python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Linux/macOS:
# source venv/bin/activate

pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

FastAPI starts on `http://127.0.0.1:8000` (interactive OpenAPI docs at `http://127.0.0.1:8000/docs`, health check at `http://127.0.0.1:8000/health`). SQLAlchemy automatically creates `backend/network_analyzer.db` on startup.

### Frontend Setup

```bash
cd Realtime-Network-Telemetry-and-Security-Auditor/frontend
npm install
npm run dev
```

Vite serves the dashboard locally (typically `http://localhost:5173`) and connects to `localhost:8000` by default unless `VITE_BACKEND_IP` is set.

---

## 14. Environment Variables

Variables observed in [`backend/app/main.py`](backend/app/main.py), [`frontend/src/App.tsx`](frontend/src/App.tsx), and [`loadtest/locustfile.py`](loadtest/locustfile.py):

| Variable | Component | Default | Required | Purpose & Security Notes |
| :--- | :--- | :--- | :--- | :--- |
| `API_SECURITY_TOKEN` | Backend | `None` (disabled) | Optional | Query token required on `/api/scan` and `/api/speedtest`. **If unset, those routes are unauthenticated.** |
| `PING_TARGET_HOST` | Backend | `"8.8.8.8"` | Optional | Target IP/hostname probed every telemetry cycle via `ping3`. |
| `LATENCY_WARNING_THRESHOLD_MS` | Backend | `"120.0"` | Optional | Latency (`ms`) threshold triggering `WARNING` alerts in `SystemAlert`. |
| `PACKET_LOSS_CRITICAL_THRESHOLD_PCT` | Backend | `"10.0"` | Optional | Packet loss (`%`) threshold triggering `CRITICAL` alerts in `SystemAlert`. |
| `DATABASE_URL` | Backend (`main.py`) | `"sqlite:///./network_analyzer.db"` | Optional | Read in `main.py:38`, **however [`backend/app/database.py:7`](backend/app/database.py#L7) currently hardcodes `sqlite:///./network_analyzer.db`** rather than reading `os.getenv("DATABASE_URL")`. |
| `VITE_BACKEND_IP` | Frontend | `"localhost:8000"` | Optional | Hostname/port injected at Vite build time (`frontend/.env.production` sets `telemetry-kamlesh.duckdns.org`). |
| `LOADTEST_INCLUDE_SCAN` | Load Test | `""` (`false`) | Optional | Set to `"true"` to include `GET /api/scan?ip=127.0.0.1&ports=80,443` in Locust runs. |
| `LOADTEST_API_TOKEN` | Load Test | `""` | Optional | Token appended to `/api/scan` when `API_SECURITY_TOKEN` is enabled on the target backend. |

### Safe `.env.example` (Backend)

```dotenv
API_SECURITY_TOKEN=replace-with-strong-random-token
PING_TARGET_HOST=8.8.8.8
LATENCY_WARNING_THRESHOLD_MS=120.0
PACKET_LOSS_CRITICAL_THRESHOLD_PCT=10.0
```

---

## 15. Testing and Quality Assurance

### Backend Test Suite (`pytest`)

Unit and integration tests live in [`backend/tests/test_main.py`](backend/tests/test_main.py) and [`backend/tests/test_resilience.py`](backend/tests/test_resilience.py). [`backend/tests/conftest.py`](backend/tests/conftest.py) overrides `get_db` with an isolated in-memory SQLite engine (`sqlite:///:memory:`) and mocks external hardware/network dependencies (`ping3.ping`, `get_bandwidth_usage`, `run_speedtest_async`, `global_sniffer`).

Coverage includes:
* **API & WebSocket Integration:** `/health` (`200` and `503` DB error), `/metrics`, `/api/history/latency`, `/api/alerts`, `/api/speedtest`, `/api/history/speedtest`, `/api/sniffer/stats`, `/ws/telemetry`, and CORS headers.
* **Port Scanner:** Async port discovery (`asyncio.open_connection` mocking) and `asyncio.Semaphore(100)` enforcement.
* **Telemetry & Sniffer Logic:** Jitter math, mocked `ping_host` / `run_traceroute` / `get_bandwidth_usage` / `run_speedtest_sync`, Scapy packet callback parsing, and `CPUTelemetry` / `DiskTelemetry`.
* **Resilience & DB Behavior:** Bulk commit latency (`< 1.0 ms/record`), backoff capping, `retry_sync` / `retry_async` timeouts and retries, `commit_with_retry` rollback/recovery on `OperationalError`, and `/api/scan` `504` timeout handling.

```bash
cd backend
python -m pytest --cov=app --cov-report=term-missing tests/
```

**Latest Verified Run:** `32 passed, 8 warnings in 4.06s` with **`86%` total coverage** (`579` statements, `83` missed).

### Frontend & Infrastructure Checks

```bash
# Frontend lint and production bundle (matches frontend/package.json)
cd frontend
npm run lint
npm run build

# Terraform offline formatting and syntax validation
cd ../infra/terraform
terraform fmt -check -recursive
terraform init -backend=false
terraform validate
```

*(Note: `npm run lint` passes or runs locally via `package.json`; CI currently executes `npm ci && npm run build` without invoking `npm run lint`.)*

---

## 16. CI/CD Workflow

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) triggers on `push` and `pull_request` to `main`:

```mermaid
flowchart TD
    EVT["Trigger: push or pull_request to main"] --> J1["Job: backend (Python 3.11)"]
    EVT --> J2["Job: frontend (Node 20)"]
    EVT --> J3["Job: security (SAST & Secrets)"]
    EVT -->|pull_request only| J4["Job: terraform (PR Validation)"]

    J1 --> J1a["pip install -r requirements.txt"] --> J1b["pytest --cov=app --cov-fail-under=70"] --> J1c["Boot Uvicorn & curl /health (Fail if != healthy)"]
    J2 --> J2a["npm ci"] --> J2b["npm run build"]
    J3 --> J3a["GitLeaks Secret Scan (continue-on-error: true)"] --> J3b["Semgrep SAST Scan (continue-on-error: true)"]
    J4 --> J4a["terraform fmt -check -recursive"] --> J4b["terraform init -backend=false & validate"] --> J4c{"AWS_ACCESS_KEY_ID & SECRET Set?"}
    J4c -->|Yes| J4d["terraform init & terraform plan (No Apply)"]
    J4c -->|No| J4e["Skip Remote Init & Plan with Notice"]
```

* **Required Secrets for Live PR `terraform plan`:** `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` in GitHub Repository Secrets (plus a bootstrapped S3 state bucket and DynamoDB lock table).
* **Automated vs. Manual Boundary:** CI automates testing, `/health` smoke verification, frontend builds, non-blocking security scans (`continue-on-error: true`), and PR Terraform validation/planning. Production deployment (`deploy_s3.ps1`, `terraform apply`, EC2 service updates, Azure uploads) is performed manually.

---

## 17. Deployment Architecture

### AWS Deployment

* **Backend (EC2):** Documented as an Ubuntu EC2 instance running Uvicorn on `127.0.0.1:8000` behind an Nginx reverse proxy terminating TLS and forwarding `https://` and `wss://` traffic (`telemetry-kamlesh.duckdns.org`).
* **Frontend (S3 + CloudFront):**
  * [`deploy_s3.ps1`](deploy_s3.ps1) builds `frontend/dist`, creates/configures a public S3 static website bucket (`ap-south-1` default), and runs `aws s3 sync`.
  * [`infra/terraform/`](infra/terraform/main.tf) defines an upgraded declarative setup using **CloudFront Origin Access Control (OAC)**, keeping S3 public access blocked while permitting `s3:GetObject` exclusively to CloudFront via `AWS:SourceArn`, with `403`/`404` SPA rewrites to `/index.html`.

### Azure Deployment

* Live static frontend served via Azure Blob Storage static website hosting (`$web` container) at [https://telemetrykamlesh05.z29.web.core.windows.net/](https://telemetrykamlesh05.z29.web.core.windows.net/), connecting to the same backend endpoint configured in `frontend/.env.production`.

---

## 18. Docker and Kubernetes

### Docker

```bash
# Build and run backend (with NET_RAW capability from backend/Dockerfile)
docker build -t telemetry-backend:latest ./backend
docker run -d -p 8000:8000 --cap-add=NET_RAW --name telemetry-backend telemetry-backend:latest

# Build and run frontend (Nginx serving built Vite assets)
docker build -t telemetry-frontend:latest ./frontend
docker run -d -p 3000:80 --name telemetry-frontend telemetry-frontend:latest
```

### Kubernetes Manifests (`k8s/`)

| Manifest | Purpose | Key Settings & Caveats |
| :--- | :--- | :--- |
| [`k8s/backend-deployment.yaml`](k8s/backend-deployment.yaml) | Backend `Deployment` + `ClusterIP` `Service` (`:8000`) | `replicas: 1`, `imagePullPolicy: Never` (local/Minikube image convention), `runAsNonRoot: true` (`UID 1000`), `capabilities.add: ["NET_RAW"]`, `readinessProbe` & `livenessProbe` on `GET /health`. |
| [`k8s/frontend-deployment.yaml`](k8s/frontend-deployment.yaml) | Frontend `Deployment` + `NodePort` `Service` (`:30080`) | `runAsNonRoot: true` (`UID 101`), `allowPrivilegeEscalation: false`, `readinessProbe` & `livenessProbe` on `GET /`. |
| [`k8s/network-policy.yaml`](k8s/network-policy.yaml) | Pod ingress isolation (`restrict-backend-access`) | Restricts ingress to `app: telemetry-backend` TCP `:8000` exclusively from `app: telemetry-frontend` pods (requires a CNI plugin that enforces `NetworkPolicy`, e.g., Calico/Cilium). |
| [`k8s/secrets.yaml`](k8s/secrets.yaml) | Sample `telemetry-secrets` (`API_SECURITY_TOKEN`, `PING_TARGET_HOST`) | **Example placeholder values only** — replace before applying to any cluster. |
| [`k8s/prometheus-alert-rules.yaml`](k8s/prometheus-alert-rules.yaml) | Sample `PrometheusRule` alerts | Triggers on `up == 0`, pod restart spikes, and `probe_success == 0` (requires Prometheus Operator + blackbox/kube-state-metrics). |

> **Configuration Status:** The Kubernetes manifests and `PrometheusRule` are declarative cluster configurations included in the repository; they are **not** verified against a live managed AKS/EKS cluster in this workspace.

---

## 19. Infrastructure as Code

[`infra/terraform/`](infra/terraform/README.md) provisions the AWS static frontend via a reusable `./modules/static_frontend` module and stores remote state in S3 (`telemetry-auditor-tfstate`) with DynamoDB locking (`telemetry-auditor-tflock`).

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars   # set a globally unique bucket_name

terraform init                               # initialize providers & S3+DynamoDB remote backend
terraform plan -var-file="terraform.tfvars"  # preview changes (verified: 7 to add, 0 to change, 0 to destroy)
terraform apply -var-file="terraform.tfvars" # provision S3 bucket, OAC, CloudFront, and bucket policy
terraform destroy -var-file="terraform.tfvars" # tear down Terraform-managed resources
```

*Remote state bootstrap (S3 bucket + DynamoDB table) is documented step-by-step in [`infra/terraform/README.md`](infra/terraform/README.md).*

---

## 20. Operational Runbook

Full triage steps, commands, and escalation SLAs are documented in [`RUNBOOK.md`](RUNBOOK.md). Quick summary:

* **Health Verification:** `curl -i http://127.0.0.1:8000/health` (returns `200` when SQLite `SELECT 1` succeeds; `503` on database failure) and `curl -s http://127.0.0.1:8000/metrics`.
* **Pod Crash Loop (`CrashLoopBackOff`):** Inspect `kubectl describe pod -l app=telemetry-backend` and `kubectl logs ... --previous` for missing `telemetry-secrets`, UID `1000` SQLite write permissions, or `NET_RAW` capability issues.
* **High Latency:** Check `/metrics`, `kubectl top pods`, and `PING_TARGET_HOST` reachability; reproduce tail latency with `loadtest/locustfile.py`.
* **Deployment Rollback:** Run `kubectl rollout undo deployment/telemetry-backend` for Kubernetes or invalidate CloudFront (`aws cloudfront create-invalidation`) after restoring versioned S3 objects.
* **Database / Disk Full (`OperationalError`):** Free host journal/apt caches, prune rows > 12h with `VACUUM`, and keep `replicas: 1` while running SQLite.
* **Scapy Windows Permissions:** Non-admin shells on Windows log an Npcap `OSError` in `Thread-1` without crashing FastAPI; run elevated or grant `cap_net_raw+ep` on Linux for live packet capture.

---

## 21. Current Limitations

Identified directly during codebase inspection:
1. **Event-Loop Blocking in Telemetry Loop:** `telemetry_background_loop()` calls `pipeline.collect()` synchronously on the `asyncio` event loop, blocking HTTP/WS requests during `get_bandwidth_usage(interval=1.0)` (`time.sleep(1.0)`) and `ping_host` — confirmed by Locust (`16 ms` `p50` vs. `1.9 s` `p95`).
2. **Hardcoded SQLite Connection String:** `backend/app/database.py:7` hardcodes `DATABASE_URL = "sqlite:///./network_analyzer.db"`, ignoring `os.getenv("DATABASE_URL")` set in `main.py`, and lacks Alembic schema migrations.
3. **Single-Writer SQLite Ceiling:** SQLite file locking prevents horizontal backend scaling (`replicas > 1`) and shared multi-node telemetry history.
4. **Permissive HTTP CORS & Optional Auth:** `CustomCORSMiddleware` allows `allow_origins=["*"]` on HTTP endpoints, `API_SECURITY_TOKEN` is optional and sent via query string, `/metrics`/`/api/history/*`/`/ws/telemetry` have no auth, and `/api/speedtest` returns raw exception strings on `500`.
5. **No Per-IP Rate Limiting:** No middleware limits burst scan or speedtest requests per client IP.
6. **Fixed Frontend WS Reconnect:** `App.tsx:97` uses a fixed `3,000 ms` `setTimeout` instead of exponential backoff with jitter.
7. **Non-Blocking Security Gates & Unverified K8s Runtime:** `GitLeaks` and `Semgrep` use `continue-on-error: true` in CI, `npm run lint` is not in CI, `GET /metrics` outputs custom JSON rather than Prometheus text format, and `k8s/` manifests have not been runtime-verified on a live cluster here.

---

## 22. Roadmap

Proposed engineering improvements:
* Offload `pipeline.collect()` via `await asyncio.to_thread(pipeline.collect)` and re-run Locust (`-u 50`, `-u 100`, `-u 200`) to eliminate the ~1.5s `p95` tail spike.
* Wire `os.getenv("DATABASE_URL")` cleanly in `database.py`, add Alembic migrations, and support PostgreSQL/TimescaleDB for multi-replica deployments.
* Replace `allow_origins=["*"]` with configurable `ALLOWED_ORIGINS`, move API auth from query params to `Authorization: Bearer` headers, mask `500` error strings, and add per-IP rate limiting.
* Implement genuine exponential backoff with jitter in `frontend/src/App.tsx` `ws.onclose` and add frontend unit/CI lint checks.
* Add a Prometheus text `/metrics` endpoint (e.g., `prometheus_client`) and publish versioned Docker images via CI/CD.

---

## 23. Contributing

1. Fork the repository and create a feature branch (`git checkout -b feat/your-change`).
2. Keep backend tests green (`cd backend && python -m pytest --cov=app --cov-fail-under=70 tests/`) and verify frontend builds (`cd frontend && npm run lint && npm run build`).
3. If modifying `infra/terraform/`, run `terraform fmt -check -recursive` and `terraform validate` before opening a pull request.
4. Open a pull request against `main` so GitHub Actions runs all verification checks.

---

## 24. License

Licensed under the [MIT License](LICENSE) — Copyright (c) 2026 Kamlesh Barik.
