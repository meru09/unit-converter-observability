import json
import logging
import os
import sys
import time
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

STUDENT_ID = os.getenv("STUDENT_ID", "YOUR_STUDENT_ID")
STUDENT_NAME = os.getenv("STUDENT_NAME", "Your Name")
LOG_FILE = os.getenv("LOG_FILE", "")


# ---------- Logging ----------
class JsonFormatter(logging.Formatter):
    """Turns every log record into one JSON line."""

    def format(self, record):
        data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname.lower(),
            "message": record.getMessage(),
            "student_id": STUDENT_ID,
        }
        data.update(getattr(record, "fields", {}))  # extra fields, if any
        return json.dumps(data)


logger = logging.getLogger("converter")
logger.setLevel(logging.INFO)
logger.propagate = False

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
logger.addHandler(handler)

if LOG_FILE:
    file_handler = logging.FileHandler(LOG_FILE)
    file_handler.setFormatter(JsonFormatter())
    logger.addHandler(file_handler)

REQUESTS = Counter(
    "http_requests_total", "Total HTTP requests", ["method", "endpoint", "status"]
)
LATENCY = Histogram(
    "http_request_duration_seconds",
    "Request latency in seconds",
    ["endpoint"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 3, 5),
)


# ---------- App ----------
app = FastAPI(title=f"Unit Converter - {STUDENT_NAME} ({STUDENT_ID})")
logger.info(f"Service started for {STUDENT_NAME} ({STUDENT_ID})")

LINEAR = {
    "length": {"m": 1.0, "km": 1000.0, "mi": 1609.344, "ft": 0.3048},
    "mass": {"kg": 1.0, "lb": 0.45359237, "g": 0.001},
}
TEMPS = {"c", "f", "k"}


def convert_value(value: float, src: str, dst: str) -> float:
    src, dst = src.lower(), dst.lower()
    if src in TEMPS and dst in TEMPS:
        celsius = {"c": value, "f": (value - 32) * 5 / 9, "k": value - 273.15}[src]
        return {"c": celsius, "f": celsius * 9 / 5 + 32, "k": celsius + 273.15}[dst]
    for units in LINEAR.values():
        if src in units and dst in units:
            return value * units[src] / units[dst]
    raise ValueError(f"Cannot convert {src} to {dst}")


@app.middleware("http")
async def observe_requests(request: Request, call_next):
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        duration = time.perf_counter() - start
        route = request.scope.get("route")
        endpoint = route.path if route else "unmatched"
        if endpoint != "/metrics":
            REQUESTS.labels(request.method, endpoint, str(status)).inc()
            LATENCY.labels(endpoint).observe(duration)
        if endpoint not in ("/metrics", "/health"):
            logger.info(
                f"{request.method} {endpoint} -> {status}",
                extra={"fields": {"endpoint": endpoint, "status": status,
                                  "duration_ms": round(duration * 1000, 1)}},
            )


@app.get("/health")
def health():
    return {"status": "ok", "student_id": STUDENT_ID}


@app.get("/convert")
def convert(value: float, from_unit: str, to_unit: str):
    try:
        result = convert_value(value, from_unit, to_unit)
    except ValueError as exc:
        logger.warning(str(exc))
        return JSONResponse(status_code=400, content={"error": str(exc)})
    return {"value": value, "from": from_unit, "to": to_unit, "result": round(result, 4)}


@app.get("/slow")
def slow():
    logger.warning("Slow endpoint called")
    time.sleep(2)
    return {"status": "done"}


@app.get("/error")
def error():
    logger.error("Simulated failure on /error")
    return JSONResponse(status_code=500, content={"error": "simulated failure"})


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)