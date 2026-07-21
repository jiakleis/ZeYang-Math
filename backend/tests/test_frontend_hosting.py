from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.resources import ResourcePaths
from app.frontend import PAGE_FILES, install_frontend_routes


def frontend_resources(tmp_path: Path) -> ResourcePaths:
    root = tmp_path / "bundle"
    pages = root / "dist" / "server" / "prerendered-routes"
    assets = root / "dist" / "client" / "assets"
    pages.mkdir(parents=True)
    assets.mkdir(parents=True)
    for route, filename in PAGE_FILES.items():
        (pages / filename).write_text(
            f"<!doctype html><title>{route}</title>",
            encoding="utf-8",
        )
    (assets / "app.js").write_text("export {};", encoding="utf-8")
    (assets / "app.css").write_text("body{}", encoding="utf-8")
    client = root / "dist" / "client"
    (client / "favicon.svg").write_text("<svg></svg>", encoding="utf-8")
    return ResourcePaths.discover(root)


def create_frontend_app(tmp_path: Path) -> TestClient:
    app = FastAPI()

    @app.get("/api/v1/health")
    async def health() -> dict:
        return {"success": True}

    install_frontend_routes(app, frontend_resources(tmp_path))
    return TestClient(app)


def test_all_prerendered_pages_are_served_from_allowlist(tmp_path: Path) -> None:
    client = create_frontend_app(tmp_path)

    for route in PAGE_FILES:
        response = client.get(route)
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/html")


def test_assets_and_favicon_have_correct_content_types(tmp_path: Path) -> None:
    client = create_frontend_app(tmp_path)

    assert client.get("/assets/app.js").headers["content-type"].startswith(
        "text/javascript"
    )
    assert client.get("/assets/app.css").headers["content-type"].startswith(
        "text/css"
    )
    assert client.get("/favicon.svg").headers["content-type"].startswith(
        "image/svg+xml"
    )
    assert client.get("/favicon.ico").headers["content-type"].startswith(
        "image/svg+xml"
    )


def test_api_precedence_and_unknown_pages(tmp_path: Path) -> None:
    client = create_frontend_app(tmp_path)

    assert client.get("/api/v1/health").json() == {"success": True}
    assert client.get("/unknown-page").status_code == 404


def test_path_traversal_cannot_read_outside_assets(tmp_path: Path) -> None:
    client = create_frontend_app(tmp_path)
    secret = tmp_path / "secret.txt"
    secret.write_text("must-not-be-served", encoding="utf-8")

    for path in (
        "/assets/../secret.txt",
        "/assets/%2e%2e/secret.txt",
        "/../../secret.txt",
    ):
        response = client.get(path)
        assert response.status_code == 404
        assert "must-not-be-served" not in response.text
