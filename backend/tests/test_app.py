from fastapi.testclient import TestClient

from app.main import app


def test_fastapi_app_starts() -> None:
    with TestClient(app) as client:
        assert client.app.title == "泽洋初中数学学习系统 API"


def test_health_uses_unified_response() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {"status": "ok"},
        "message": None,
    }


def test_local_frontend_origins_are_allowed_by_cors() -> None:
    with TestClient(app) as client:
        for origin in (
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:3001",
            "http://127.0.0.1:3001",
        ):
            response = client.options(
                "/api/v1/health",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "GET",
                },
            )
            assert response.status_code == 200
            assert response.headers["access-control-allow-origin"] == origin
