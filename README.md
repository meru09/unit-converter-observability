# Unit Converter – Deploy and Observe (ESOF401 Final Assignment)

![CI](https://github.com/meru09/unit-converter-observability/actions/workflows/ci.yml/badge.svg)

**Student:** Meriem Aznag – **ID:** 20222022626  
**Course:** ESOF401 Software Deployment and Maintenance

This project is a containerized FastAPI unit conversion microservice built to demonstrate automated deployment and full-stack observability. Alongside unit conversions, it exposes simulated latency and error endpoints to test real-time metrics collection, alerting, and centralized log aggregation.

## Tools used

| Phase | Tool |
|---|---|
| Packaging | Docker + Docker Compose |
| Deployment (CI/CD) | GitHub Actions |
| Monitoring | Prometheus + Grafana |
| Logging (bonus) | Grafana Loki + Promtail |

## Endpoints

| Endpoint | What it does |
|---|---|
| `GET /health` | Returns `200 OK` with service status to verify the application is running and healthy. |
| `GET /convert?value=10&from_unit=km&to_unit=mi` | Converts a numeric value between supported units (returns `400 Bad Request` for invalid or unsupported units). |
| `GET /slow` | Simulates a high-latency response with an artificial delay to test latency dashboards and alerts. |
| `GET /error` | Intentionally triggers a `500 Internal Server Error` to simulate application failures and error logging. |
| `GET /metrics` | Exposes application and HTTP performance metrics in Prometheus exposition format. |

## Prerequisites
- **Docker & Docker Compose** (Docker Desktop on Windows/macOS, or Docker Engine + Compose plugin on Linux)
- **Git** (to clone the repository)
- **Python 3.10+** (optional, only needed if running `pytest` locally outside Docker)

## How to run
```bash
git clone https://github.com/meru09/unit-converter-observability
cd unit-converter-observability
cp .env.example .env
# edit .env: set STUDENT_NAME, STUDENT_ID, GRAFANA_ADMIN_USER, and GRAFANA_ADMIN_PASSWORD
docker compose up --build -d
docker compose ps
```

| Service | URL |
|---|---|
| App (API docs) | http://localhost:8000/docs |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |

## Generate traffic
```bash
for i in {1..30}; do
  curl -s "http://localhost:8000/convert?value=10&from_unit=km&to_unit=mi" > /dev/null
  curl -s "http://localhost:8000/convert?value=5&from_unit=c&to_unit=f" > /dev/null
  curl -s "http://localhost:8000/convert?value=10&from_unit=invalid&to_unit=mi" > /dev/null
  curl -s "http://localhost:8000/slow" > /dev/null
  curl -s "http://localhost:8000/error" > /dev/null
  sleep 0.5
done
```

## See the results
- **Metrics:** Open **Grafana** (`http://localhost:3000` → **Dashboards** → **Unit Converter Dashboard - Meriem - 20222022626**) to view total request rate, HTTP status code distribution (`2xx`, `4xx`, `5xx`), and p95/p99 request latency.
- **Alerts:** Navigate to **Prometheus** (`http://localhost:9090/alerts`) or **Grafana** (**Alerting → Alert rules**) to inspect `HighErrorRate` and `AppDown`. Trigger `HighErrorRate` by repeatedly hitting `/error` (exceeds 5% 5xx error rate for 30s).
- **Logs:** Go to **Grafana → Explore → Loki**, and query `{app="unit-converter"}` and `{app="unit-converter", level="error"}`.

## Run the tests
```bash
pip install -r requirements-dev.txt
python -m pytest -v
```

## CI/CD pipeline
On every push or pull request to `main`, GitHub Actions runs an automated pipeline that installs dependencies, executes the `pytest` suite, and builds the Docker image. Once all tests pass, the pipeline packages and pushes the container image to **GitHub Container Registry (`ghcr.io`)**.

## Stop
```bash
docker compose down        # add -v to also delete stored data
```
