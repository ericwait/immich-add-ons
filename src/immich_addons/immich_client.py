"""Async HTTP client for the Immich REST API (verified against v3.4.2)."""

from __future__ import annotations

from typing import Any

import httpx

_UNSET = object()


class ImmichApiError(Exception):
    """Raised when Immich rejects or fails an API call."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class ImmichClient:
    """Typed async wrapper around Immich's REST API."""

    def __init__(
        self,
        base_url: str,
        *,
        bearer_token: str | None = None,
        api_key: str | None = None,
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        headers: dict[str, str] = {"Accept": "application/json"}
        if bearer_token:
            headers["Authorization"] = f"Bearer {bearer_token}"
        elif api_key:
            headers["x-api-key"] = api_key
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers=headers,
            timeout=timeout,
            transport=transport,
        )

    async def __aenter__(self) -> ImmichClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def close(self) -> None:
        """Close the underlying httpx client."""
        await self._client.aclose()

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        try:
            resp = await self._client.request(method, path, json=json, params=params)
        except httpx.HTTPError as exc:
            raise ImmichApiError(502, f"Unable to reach Immich at {self.base_url}: {exc}") from exc
        if resp.status_code >= 400:
            detail = resp.text
            try:
                body = resp.json()
                if isinstance(body, dict) and "message" in body:
                    detail = str(body["message"])
            except ValueError:
                pass
            raise ImmichApiError(resp.status_code, detail or f"Immich HTTP {resp.status_code}")
        if resp.status_code == 204 or not resp.content:
            return None
        return resp.json()

    async def server_version(self) -> dict[str, Any]:
        """Fetch Immich server version metadata."""
        data = await self._request("GET", "/api/server/version")
        return dict(data) if isinstance(data, dict) else {}

    async def login(self, email: str, password: str) -> dict[str, Any]:
        """Authenticate with Immich credentials and return login payload."""
        data = await self._request(
            "POST",
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        return dict(data)

    async def validate_token(self) -> bool:
        """Return True if the current Bearer token is valid."""
        data = await self._request("POST", "/api/auth/validateToken")
        return bool(isinstance(data, dict) and data.get("authStatus"))

    async def logout(self) -> None:
        """Invalidate the current Immich access token."""
        await self._request("POST", "/api/auth/logout")

    async def get_my_user(self) -> dict[str, Any]:
        """Fetch the authenticated user's profile."""
        data = await self._request("GET", "/api/users/me")
        return dict(data)

    async def get_asset(self, asset_id: str) -> dict[str, Any]:
        """Fetch a single Immich asset with EXIF and tags."""
        data = await self._request("GET", f"/api/assets/{asset_id}")
        return dict(data)

    async def update_asset(
        self,
        asset_id: str,
        *,
        rating: int | object | None = _UNSET,
        is_favorite: bool | object = _UNSET,
        visibility: str | object = _UNSET,
        description: str | object = _UNSET,
    ) -> dict[str, Any]:
        """Update asset metadata fields on Immich (sends `rating: null` when clearing)."""
        payload: dict[str, Any] = {}
        if rating is not _UNSET:
            payload["rating"] = rating
        if is_favorite is not _UNSET:
            payload["isFavorite"] = is_favorite
        if visibility is not _UNSET:
            payload["visibility"] = visibility
        if description is not _UNSET:
            payload["description"] = description
        data = await self._request("PUT", f"/api/assets/{asset_id}", json=payload)
        return dict(data)

    async def delete_assets(self, asset_ids: list[str], *, force: bool = False) -> None:
        """Move assets to Immich trash (or permanently delete when force=True)."""
        await self._request("DELETE", "/api/assets", json={"ids": asset_ids, "force": force})

    async def search_metadata(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Query Immich metadata search endpoint."""
        data = await self._request("POST", "/api/search/metadata", json=payload)
        return dict(data)

    async def search_smart(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Query Immich CLIP smart search endpoint."""
        data = await self._request("POST", "/api/search/smart", json=payload)
        return dict(data)

    async def list_albums(self) -> list[dict[str, Any]]:
        """List all albums accessible to the authenticated user."""
        data = await self._request("GET", "/api/albums")
        return list(data) if isinstance(data, list) else []

    async def get_album(self, album_id: str) -> dict[str, Any]:
        """Fetch an album including its assets."""
        data = await self._request("GET", f"/api/albums/{album_id}")
        return dict(data)

    async def list_folder_paths(self) -> list[str]:
        """List unique folder paths indexed by Immich."""
        data = await self._request("GET", "/api/view/folder/unique-paths")
        return [str(p) for p in data] if isinstance(data, list) else []

    async def list_folder_assets(self, path: str) -> list[dict[str, Any]]:
        """List assets under a specific folder path."""
        data = await self._request("GET", "/api/view/folder", params={"path": path})
        return list(data) if isinstance(data, list) else []

    async def list_tags(self) -> list[dict[str, Any]]:
        """List all tags visible to the authenticated user."""
        data = await self._request("GET", "/api/tags")
        return list(data) if isinstance(data, list) else []

    async def upsert_tags(self, tags: list[str]) -> list[dict[str, Any]]:
        """Create or fetch tags by name/path (`PUT /api/tags`)."""
        data = await self._request("PUT", "/api/tags", json={"tags": tags})
        return list(data) if isinstance(data, list) else []

    async def tag_assets(self, tag_id: str, asset_ids: list[str]) -> None:
        """Attach a tag to one or more assets."""
        await self._request("PUT", f"/api/tags/{tag_id}/assets", json={"ids": asset_ids})

    async def untag_assets(self, tag_id: str, asset_ids: list[str]) -> None:
        """Detach a tag from one or more assets."""
        await self._request("DELETE", f"/api/tags/{tag_id}/assets", json={"ids": asset_ids})

    async def fetch_media(self, asset_id: str, kind: str) -> tuple[bytes, str]:
        """Fetch binary media bytes and Content-Type from Immich."""
        if kind == "thumbnail":
            path = f"/api/assets/{asset_id}/thumbnail"
            params: dict[str, Any] | None = {"size": "thumbnail"}
        elif kind == "preview":
            path = f"/api/assets/{asset_id}/thumbnail"
            params = {"size": "preview"}
        elif kind == "original":
            path = f"/api/assets/{asset_id}/original"
            params = None
        elif kind == "video":
            path = f"/api/assets/{asset_id}/video/playback"
            params = None
        else:
            raise ValueError(f"Unsupported media kind: {kind}")

        try:
            resp = await self._client.get(path, params=params)
        except httpx.HTTPError as exc:
            raise ImmichApiError(502, f"Unable to stream media from Immich: {exc}") from exc
        if resp.status_code >= 400:
            raise ImmichApiError(resp.status_code, f"Immich media error HTTP {resp.status_code}")
        content_type = resp.headers.get("content-type", "application/octet-stream")
        return resp.content, content_type
