"""End-to-end smoke test verifying built SPA serving, health, and OpenAPI routes."""

from __future__ import annotations

from pathlib import Path

import httpx
import respx
from fastapi.testclient import TestClient

from immich_addons.app import create_app
from immich_addons.config import Settings


def test_built_spa_and_health_endpoint(tmp_path: Path) -> None:
    dist_dir = Path("web/dist")
    if not (dist_dir / "index.html").is_file():
        dist_dir = tmp_path / "web_dist"
        dist_dir.mkdir(parents=True)
        (dist_dir / "index.html").write_text(
            "<html><body>immich-add-ons</body></html>",
            encoding="utf-8",
        )

    mock_router = respx.MockRouter(assert_all_called=False)
    mock_router.get("http://immich.test/api/server/version").mock(
        return_value=httpx.Response(200, json={"major": 3, "minor": 4, "patch": 2})
    )
    settings = Settings(
        immich_url="http://immich.test",
        addons_db_path=tmp_path / "smoke.db",
        web_dist_dir=dist_dir,
    )
    app = create_app(settings, immich_transport=httpx.MockTransport(mock_router.handler))

    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        root_html = client.get("/")
        assert root_html.status_code == 200
        assert "<!doctype html>" in root_html.text.lower() or "immich-add-ons" in root_html.text

        openapi = client.get("/openapi.json")
        assert openapi.status_code == 200
        paths = openapi.json()["paths"]
        assert "/api/queues/query" in paths
        assert "/api/assets/{asset_id}/rating" in paths
        assert "/api/assets/{asset_id}/tags" in paths
