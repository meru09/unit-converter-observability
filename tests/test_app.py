from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_convert_km_to_miles():
    response = client.get("/convert", params={"value": 10, "from_unit": "km", "to_unit": "mi"})
    assert response.status_code == 200
    assert abs(response.json()["result"] - 6.2137) < 0.001


def test_convert_celsius_to_fahrenheit():
    response = client.get("/convert", params={"value": 100, "from_unit": "c", "to_unit": "f"})
    assert response.json()["result"] == 212.0


def test_invalid_conversion_returns_400():
    response = client.get("/convert", params={"value": 1, "from_unit": "km", "to_unit": "kg"})
    assert response.status_code == 400


def test_error_endpoint_returns_500():
    response = client.get("/error")
    assert response.status_code == 500
    
def test_metrics_exposed():
    client.get("/health")
    body = client.get("/metrics").text
    assert "http_requests_total" in body