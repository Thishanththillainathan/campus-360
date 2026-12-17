from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_connected():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "connected",
        "service": "campus360-api",
    }


def test_cors_production_origin_and_preflight():
    prod_origin = "https://campus360-web-h044.onrender.com"
    client = TestClient(app)

    health = client.get("/health", headers={"Origin": prod_origin})
    assert health.status_code == 200
    assert health.headers.get("access-control-allow-origin") == prod_origin
    assert health.headers.get("access-control-allow-credentials") == "true"

    for path in ("/api/v1/auth/login", "/api/v1/auth/register"):
        preflight = client.options(
            path,
            headers={
                "Origin": prod_origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Authorization, Content-Type",
            },
        )
        assert preflight.status_code == 200, f"Preflight failed on {path}: {preflight.text}"
        assert preflight.headers.get("access-control-allow-origin") == prod_origin
        assert preflight.headers.get("access-control-allow-credentials") == "true"
        assert "POST" in (preflight.headers.get("access-control-allow-methods") or "")
