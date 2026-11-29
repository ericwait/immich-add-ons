"""Integration tests: FastAPI + real SQLite + real disk XMP + respx Immich mock."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import respx
from fastapi.testclient import TestClient

from immich_addons.app import create_app
from immich_addons.config import Settings
from immich_addons.xmp import read_xmp


class FakeImmichState:
    """In-memory state backing mocked Immich HTTP routes."""

    def __init__(self) -> None:
        self.assets: dict[str, dict[str, Any]] = {
            "asset-1": {
                "id": "asset-1",
                "type": "IMAGE",
                "originalFileName": "IMG_0001.CR3",
                "originalPath": "/external/2026/IMG_0001.CR3",
                "fileCreatedAt": "2026-10-01T12:00:00.000Z",
                "isFavorite": False,
                "visibility": "timeline",
                "tags": [],
                "exifInfo": {
                    "rating": None,
                    "make": "Canon",
                    "model": "EOS R5",
                    "description": None,
                },
            },
            "asset-2": {
                "id": "asset-2",
                "type": "VIDEO",
                "originalFileName": "CLIP_0002.MP4",
                "originalPath": "/external/2026/CLIP_0002.MP4",
                "fileCreatedAt": "2026-10-02T12:00:00.000Z",
                "isFavorite": False,
                "visibility": "timeline",
                "tags": [],
                "exifInfo": {"rating": 3},
            },
        }
        self.tags: dict[str, dict[str, Any]] = {}
        self.last_put_payload: dict[str, Any] | None = None
        self.trashed_ids: list[str] = []


def _mount_immich_mock(router: respx.MockRouter, state: FakeImmichState) -> None:
    router.get("http://immich.test/api/server/version").mock(
        return_value=httpx.Response(200, json={"major": 3, "minor": 4, "patch": 2})
    )
    router.post("http://immich.test/api/auth/login").mock(
        return_value=httpx.Response(
            200,
            json={
                "accessToken": "tok-user-123",
                "userId": "user-1",
                "userEmail": "eric@example.com",
                "name": "Eric",
                "isAdmin": True,
            },
        )
    )
    router.post("http://immich.test/api/auth/logout").mock(return_value=httpx.Response(204))
    router.get("http://immich.test/api/users/me").mock(
        return_value=httpx.Response(
            200,
            json={"id": "user-1", "email": "eric@example.com", "name": "Eric", "isAdmin": True},
        )
    )
    router.get("http://immich.test/api/albums").mock(
        return_value=httpx.Response(
            200, json=[{"id": "alb-1", "albumName": "Utah 2026", "assetCount": 1}]
        )
    )
    router.get("http://immich.test/api/albums/alb-1").mock(
        return_value=httpx.Response(
            200,
            json={"id": "alb-1", "albumName": "Utah 2026", "assets": [state.assets["asset-1"]]},
        )
    )
    router.get("http://immich.test/api/tags").mock(
        side_effect=lambda _req: httpx.Response(200, json=list(state.tags.values()))
    )
    router.get("http://immich.test/api/view/folder/unique-paths").mock(
        return_value=httpx.Response(200, json=["/external/2026"])
    )
    router.get("http://immich.test/api/view/folder").mock(
        return_value=httpx.Response(200, json=list(state.assets.values()))
    )

    def _search_metadata(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode())
        items = list(state.assets.values())
        if "rating" in body and body["rating"] is None:
            items = [a for a in items if a["exifInfo"].get("rating") is None]
        return httpx.Response(
            200,
            json={"assets": {"items": items, "total": len(items), "nextPage": None}},
        )

    router.post("http://immich.test/api/search/metadata").mock(side_effect=_search_metadata)

    def _get_asset(_req: httpx.Request, asset_id: str) -> httpx.Response:
        asset = state.assets.get(asset_id)
        if not asset:
            return httpx.Response(404, json={"message": "Not found"})
        return httpx.Response(200, json=asset)

    def _put_asset(request: httpx.Request, asset_id: str) -> httpx.Response:
        payload = json.loads(request.content.decode())
        state.last_put_payload = payload
        asset = state.assets[asset_id]
        if "rating" in payload:
            asset["exifInfo"]["rating"] = payload["rating"]
        if "isFavorite" in payload:
            asset["isFavorite"] = payload["isFavorite"]
        if "visibility" in payload:
            asset["visibility"] = payload["visibility"]
        return httpx.Response(200, json=asset)

    router.get(url__regex=r"http://immich\.test/api/assets/(?P<asset_id>[^/]+)$").mock(
        side_effect=_get_asset
    )
    router.put(url__regex=r"http://immich\.test/api/assets/(?P<asset_id>[^/]+)$").mock(
        side_effect=_put_asset
    )

    def _upsert_tags(request: httpx.Request) -> httpx.Response:
        names = json.loads(request.content.decode())["tags"]
        created = []
        for name in names:
            tid = f"tag-{len(state.tags) + 1}"
            tag = {"id": tid, "name": name.split("/")[-1], "value": name, "color": None}
            state.tags[tid] = tag
            created.append(tag)
        return httpx.Response(200, json=created)

    router.put("http://immich.test/api/tags").mock(side_effect=_upsert_tags)

    def _tag_assets(request: httpx.Request, tag_id: str) -> httpx.Response:
        ids = json.loads(request.content.decode())["ids"]
        tag = state.tags[tag_id]
        for aid in ids:
            existing_ids = {t["id"] for t in state.assets[aid]["tags"]}
            if tag_id not in existing_ids:
                state.assets[aid]["tags"].append(tag)
        return httpx.Response(200, json={"count": len(ids)})

    def _untag_assets(request: httpx.Request, tag_id: str) -> httpx.Response:
        ids = json.loads(request.content.decode())["ids"]
        for aid in ids:
            state.assets[aid]["tags"] = [t for t in state.assets[aid]["tags"] if t["id"] != tag_id]
        return httpx.Response(200, json={"count": len(ids)})

    router.put(url__regex=r"http://immich\.test/api/tags/(?P<tag_id>[^/]+)/assets$").mock(
        side_effect=_tag_assets
    )
    router.delete(url__regex=r"http://immich\.test/api/tags/(?P<tag_id>[^/]+)/assets$").mock(
        side_effect=_untag_assets
    )

    def _delete_assets(request: httpx.Request) -> httpx.Response:
        ids = json.loads(request.content.decode())["ids"]
        state.trashed_ids.extend(ids)
        for aid in ids:
            state.assets.pop(aid, None)
        return httpx.Response(204)

    router.delete("http://immich.test/api/assets").mock(side_effect=_delete_assets)
    router.get("http://immich.test/api/assets/asset-1/thumbnail").mock(
        return_value=httpx.Response(
            200,
            content=b"jpeg-bytes",
            headers={"content-type": "image/jpeg"},
        )
    )


def test_full_triage_and_mandatory_xmp_sync(tmp_path: Path) -> None:
    media_root = tmp_path / "nas_raw"
    (media_root / "2026").mkdir(parents=True)
    (media_root / "2026" / "IMG_0001.CR3").write_bytes(b"raw")
    (media_root / "2026" / "CLIP_0002.MP4").write_bytes(b"mp4")

    settings = Settings(
        immich_url="http://immich.test",
        immich_path_map=f"/external={media_root}",
        addons_db_path=tmp_path / "addons.db",
        xmp_require_sidecar=True,
        web_dist_dir=tmp_path / "missing-web-dist",
    )
    state = FakeImmichState()
    mock_router = respx.MockRouter(assert_all_called=False)
    _mount_immich_mock(mock_router, state)
    transport = httpx.MockTransport(mock_router.handler)

    app = create_app(settings, immich_transport=transport)
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["immich_version"] == "3.4.2"

        # Unauthenticated requests fail cleanly
        assert client.get("/api/auth/me").status_code == 401

        # Sign in via Immich token passthrough
        login = client.post("/api/auth/login", json={"email": "eric@example.com", "password": "pw"})
        assert login.status_code == 200
        assert login.json()["email"] == "eric@example.com"

        # Unrated queue returns asset-1 only
        queue = client.post("/api/queues/query", json={"mode": "unrated"})
        assert queue.status_code == 200
        assert [a["id"] for a in queue.json()["items"]] == ["asset-1"]

        # Rate 5 stars -> updates Immich AND writes Lightroom-compatible XMP on disk
        rated = client.patch("/api/assets/asset-1/rating", json={"rating": 5})
        assert rated.status_code == 200
        assert rated.json()["asset"]["rating"] == 5
        assert rated.json()["xmp"]["status"] == "written"

        xmp_path = media_root / "2026" / "IMG_0001.xmp"
        assert xmp_path.is_file()
        assert read_xmp(xmp_path).rating == 5

        # Add hierarchical tag -> updates Immich + XMP
        tagged = client.put("/api/assets/asset-1/tags", json={"add_tags": ["portfolio/desert"]})
        assert tagged.status_code == 200
        assert read_xmp(xmp_path).tags == ["portfolio/desert"]

        # Pick action -> sets xmp:Label="Pick"
        picked = client.post("/api/assets/asset-1/action", json={"action": "pick"})
        assert picked.status_code == 200
        assert read_xmp(xmp_path).label == "Pick"

        # Clear rating sends explicit `rating: null` to Immich and writes Rating="0" to XMP
        cleared = client.patch("/api/assets/asset-1/rating", json={"rating": None})
        assert cleared.status_code == 200
        assert state.last_put_payload == {"rating": None}
        assert read_xmp(xmp_path).rating is None

        # Media proxy works with session cookie
        media = client.get("/api/assets/asset-1/media/preview")
        assert media.status_code == 200
        assert media.content == b"jpeg-bytes"

        # Audit log recorded all mutations in real SQLite
        log_res = client.get("/api/sync/log")
        assert log_res.status_code == 200
        assert len(log_res.json()["entries"]) == 4

        # Trash moves asset to Immich trash
        trashed = client.post("/api/assets/asset-1/action", json={"action": "trash"})
        assert trashed.status_code == 200
        assert state.trashed_ids == ["asset-1"]


def test_missing_path_mapping_fails_loudly_with_422(tmp_path: Path) -> None:
    settings = Settings(
        immich_url="http://immich.test",
        immich_path_map="",
        addons_db_path=tmp_path / "addons.db",
        xmp_require_sidecar=True,
        web_dist_dir=tmp_path / "missing-web-dist",
    )
    state = FakeImmichState()
    mock_router = respx.MockRouter(assert_all_called=False)
    _mount_immich_mock(mock_router, state)
    transport = httpx.MockTransport(mock_router.handler)

    app = create_app(settings, immich_transport=transport)
    with TestClient(app) as client:
        client.post("/api/auth/login", json={"email": "eric@example.com", "password": "pw"})
        res = client.patch("/api/assets/asset-1/rating", json={"rating": 4})
        assert res.status_code == 422
        assert "IMMICH_PATH_MAP" in res.json()["detail"]

        log_res = client.get("/api/sync/log")
        assert log_res.json()["entries"][0]["xmp_status"] == "failed"
