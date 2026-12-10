# Operations Runbook — Real-time Network Telemetry & Security Auditor

This runbook covers incident triage, diagnosis, remediation, and escalation for the FastAPI backend (`telemetry-backend`), React frontend (`telemetry-frontend`), Kubernetes deployment (`k8s/`), and AWS S3/CloudFront hosting.

**Health & Metrics Endpoints:**
- `GET /health` — Returns `200 OK` (`{"status": "healthy", "database": "ok"}`) or `503 Service Unavailable` if SQLite connectivity fails. Used by Kubernetes `readinessProbe` and `livenessProbe`.
- `GET /metrics` — Returns scanner throughput (`ports_per_second`), EMA DB write latency (`db_write_latency_ms`), active WebSocket clients, and uptime.

---

## 1. Pod Crash Loop (`CrashLoopBackOff`)

### Symptoms
- `kubectl get pods` shows `CrashLoopBackOff` or high `RESTARTS` count on `telemetry-backend` or `telemetry-frontend`.
- Alert fired: `TelemetryBackendCrashLooping` or `TelemetryBackendDown`.
- Dashboard WebSocket stays disconnected and REST requests return `502` / `503`.

### Diagnosis Commands
```bash
# 1. Inspect pod status and recent restarts
kubectl get pods -l app=telemetry-backend -o wide

# 2. Check probe failures, OOMKills, or missing secrets/capabilities
kubectl describe pod -l app=telemetry-backend

# 3. Read logs from the crashed container instance
kubectl logs -l app=telemetry-backend --previous --tail=200

# 4. Inspect cluster events chronologically
kubectl get events --sort-by='.lastTimestamp' | tail -n 30
```

### Fix
- **Missing Secret (`CreateContainerConfigError`):** Apply `k8s/secrets.yaml` (or create `telemetry-secrets` with `API_SECURITY_TOKEN` and `PING_TARGET_HOST`) and restart the pod:
  ```bash
  kubectl apply -f k8s/secrets.yaml
  kubectl rollout restart deployment/telemetry-backend
  ```
- **Liveness Probe Failure on `/health`:** Confirm SQLite path permissions for UID `1000` (`runAsUser: 1000` in `k8s/backend-deployment.yaml`). Ensure `/app` or the mounted volume is writable by UID `1000`.
- **Raw Socket Capability Denied:** Verify `capabilities.add: ["NET_RAW"]` is present in `k8s/backend-deployment.yaml` and `setcap cap_net_raw+ep` succeeded in `backend/Dockerfile`. On environments disallowing `NET_RAW` (e.g., restricted serverless runtimes), verify Scapy thread failure does not terminate Uvicorn.
- **Image Missing (`ErrImageNeverPull`):** With `imagePullPolicy: Never` in `k8s/backend-deployment.yaml`, rebuild the image inside the cluster node/Minikube Docker daemon (`docker build -t telemetry-backend:latest ./backend`).

### Escalation
- **Escalate after 15 minutes** if restarts continue after secret/volume verification or if OOMKills occur repeatedly: page the **Platform / Infrastructure On-Call** to inspect node memory pressure (`kubectl describe node`) and container resource limits.

---

## 2. High Latency (REST Tail Spikes & WebSocket Delay)

### Symptoms
- REST endpoint `p95`/`p99` latency spikes above `1000 ms` while `p50` remains `< 25 ms` (observed in Locust baseline load tests when the event loop stalls during synchronous telemetry collection).
- Live WebSocket chart updates arrive slower than the 2-second interval (`> 3.5 s`).
- Users report delayed `/api/scan` or `/api/history/latency` responses.

### Diagnosis Commands
```bash
# 1. Check pod CPU and memory utilization
kubectl top pods

# 2. Check current /metrics and /health response times
curl -w "\ntime_total: %{time_total}s\n" -s http://127.0.0.1:8000/metrics
curl -w "\ntime_total: %{time_total}s\n" -s http://127.0.0.1:8000/health

# 3. Inspect backend logs for ping/speedtest timeouts or retries
kubectl logs -l app=telemetry-backend --tail=200 | grep -E "Timeout|Prune Error|DB Error|Strategy Error"

# 4. Run a targeted Locust check to reproduce p95/p99
locust -f loadtest/locustfile.py --host http://127.0.0.1:8000 --headless -u 50 -r 10 -t 30s
```

### Fix
- **Unreachable `PING_TARGET_HOST`:** If `8.8.8.8` (or configured target) is dropping ICMP packets, `NetworkTelemetry` runs `count=3` pings with retries, stalling the collection cycle. Verify ICMP reachability or update `PING_TARGET_HOST` in `telemetry-secrets` to a reachable gateway.
- **Concurrent Heavy Port Scans:** Large `/api/scan` requests (`5,000+` ports) hold up to 100 sockets (`asyncio.Semaphore(100)`) and timeout at `60s` (`HTTP 504`). Verify `/api/scan` is gated by `API_SECURITY_TOKEN` (`verify_api_token`) so unauthorized clients cannot flood scans.
- **Event Loop Contention:** Offload synchronous `pipeline.collect()` (`get_bandwidth_usage` / `ping_host`) with `asyncio.to_thread` if sustained concurrency causes `p95` REST latency to breach SLAs.
- **EC2 / Host Reverse Proxy Saturation:** Check Nginx error logs (`/var/log/nginx/error.log`) and ensure `proxy_read_timeout` is configured for long-lived WebSocket connections.

### Escalation
- **Escalate after 20 minutes** if latency remains elevated with normal CPU (`< 70%`) and healthy `PING_TARGET_HOST`: escalate to **Backend / Cloud Networking Owner** to inspect VPC egress throttling, NAT gateway limits, or reverse proxy connection limits.

---

## 3. Failed Deployment / Rollback

### Symptoms
- `kubectl rollout status` hangs (`Waiting for deployment "telemetry-backend" rollout to finish: 0 of 1 updated replicas are available...`) or fails with `ProgressDeadlineExceeded`.
- New container fails `readinessProbe` (`GET /health` returns non-200 or times out).
- Frontend deploy (`deploy_s3.ps1` or Terraform) breaks the CloudFront SPA or serves stale assets.

### Diagnosis Commands
```bash
# 1. Check Kubernetes rollout status and replica sets
kubectl rollout status deployment/telemetry-backend --timeout=60s
kubectl rollout history deployment/telemetry-backend
kubectl get rs -l app=telemetry-backend

# 2. Inspect why the new pod is not Ready
kubectl describe pod -l app=telemetry-backend | grep -A 15 "Events:"
kubectl logs -l app=telemetry-backend --tail=150

# 3. Verify CI health gate status
# Check GitHub Actions "Service Health Check Alert Gate (/health)" step output

# 4. For AWS S3/CloudFront frontend issues, inspect Terraform state/outputs
cd infra/terraform
terraform output
```

### Fix
- **Roll Back Kubernetes Deployment Immediately:**
  ```bash
  # Revert to previous healthy revision
  kubectl rollout undo deployment/telemetry-backend
  kubectl rollout status deployment/telemetry-backend
  ```
  Or roll back to a specific revision:
  ```bash
  kubectl rollout undo deployment/telemetry-backend --to-revision=<N>
  ```
- **Roll Back Frontend Assets (S3 / CloudFront):**
  Because S3 bucket versioning is enabled in `infra/terraform/modules/static_frontend/main.tf`, restore the prior `index.html` / bundle or rebuild from the last green Git tag and re-run `deploy_s3.ps1`, then invalidate CloudFront cache:
  ```bash
  aws cloudfront create-invalidation --distribution-id <CLOUDFRONT_DIST_ID> --paths "/*"
  ```

### Escalation
- **Escalate immediately (< 10 minutes)** if rollback also fails to pass `/health` readiness probes or if Terraform state lock (`telemetry-auditor-tflock`) is stuck: contact the **Release / DevOps Owner** before forcing any state unlock (`terraform force-unlock`).

---

## 4. Database Errors (`OperationalError: database is locked` / `disk is full`)

### Symptoms
- `GET /health` returns **`503 Service Unavailable`** with `{"status": "unhealthy", "database": "error"}`.
- Alert fired: `TelemetryHealthProbeFailing`.
- Backend logs show `[BACKGROUND TASK] DB Error: (sqlite3.OperationalError) database or disk is full` or `database is locked` after `commit_with_retry` exhausts retries.
- `/api/history/latency` or `/api/alerts` returns empty data or `500`.

### Diagnosis Commands
```bash
# 1. Verify health endpoint response
curl -i http://127.0.0.1:8000/health

# 2. Check container/host disk capacity and inodes
kubectl exec deployment/telemetry-backend -- df -h /
# On bare EC2 host:
df -h / && df -i /

# 3. Inspect DB error logs
kubectl logs -l app=telemetry-backend --tail=200 | grep -E "DB Error|Prune Error|OperationalError"

# 4. Check SQLite DB file size and integrity (if sqlite3 CLI is installed)
ls -lh backend/network_analyzer.db
sqlite3 backend/network_analyzer.db "PRAGMA integrity_check;"
```

### Fix
- **Disk Full (`database or disk is full`):**
  1. Free host/container space immediately (e.g., clean apt/pip/journal caches):
     ```bash
     sudo journalctl --vacuum-time=1d
     sudo apt-get clean -y
     ```
  2. Prune old telemetry rows (> 12 hours) and reclaim SQLite pages with `VACUUM`:
     ```bash
     sqlite3 backend/network_analyzer.db "DELETE FROM historical_latency WHERE timestamp < datetime('now', '-12 hours'); VACUUM;"
     ```
  3. If the SQLite file is corrupted beyond recovery, back up and remove it so SQLAlchemy recreates tables cleanly on restart:
     ```bash
     mv backend/network_analyzer.db backend/network_analyzer.db.corrupt.bak
     kubectl rollout restart deployment/telemetry-backend
     ```
- **Lock Contention (`database is locked`):**
  - Confirm `database.py` busy timeout (`timeout=10.0`) and `commit_with_retry` are active.
  - Ensure only **1 replica** writes to a local SQLite volume (`replicas: 1` in `k8s/backend-deployment.yaml`). Never scale replicas `> 1` while using SQLite; migrate `DATABASE_URL` to PostgreSQL before scaling horizontally.

### Escalation
- **Escalate after 10 minutes** if `/health` remains `503` after freeing disk space or if `PRAGMA integrity_check` fails on production data: escalate to **Database / Backend Owner** to restore from snapshot or cut over `DATABASE_URL` to managed PostgreSQL.
