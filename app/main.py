import time

from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI(title="Unit Converter")

# Each unit stores "how many base units it equals".
# Base units: metre for length, kilogram for mass.
LINEAR = {
    "length": {"m": 1.0, "km": 1000.0, "mi": 1609.344, "ft": 0.3048},
    "mass": {"kg": 1.0, "lb": 0.45359237, "g": 0.001},
}
TEMPS = {"c", "f", "k"}


def convert_value(value: float, src: str, dst: str) -> float:
    src, dst = src.lower(), dst.lower()

    # Temperature is not a simple multiplication, so it has its own branch.
    if src in TEMPS and dst in TEMPS:
        celsius = {"c": value, "f": (value - 32) * 5 / 9, "k": value - 273.15}[src]
        return {"c": celsius, "f": celsius * 9 / 5 + 32, "k": celsius + 273.15}[dst]

    # Length and mass: go through the base unit.
    for units in LINEAR.values():
        if src in units and dst in units:
            return value * units[src] / units[dst]

    raise ValueError(f"Cannot convert {src} to {dst}")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/convert")
def convert(value: float, from_unit: str, to_unit: str):
    try:
        result = convert_value(value, from_unit, to_unit)
    except ValueError as exc:
        return JSONResponse(status_code=400, content={"error": str(exc)})
    return {"value": value, "from": from_unit, "to": to_unit, "result": round(result, 4)}


@app.get("/slow")
def slow():
    time.sleep(2)
    return {"status": "done"}


@app.get("/error")
def error():
    return JSONResponse(status_code=500, content={"error": "simulated failure"})