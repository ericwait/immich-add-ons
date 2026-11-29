"""Queue builder and asset normalization service."""

from __future__ import annotations

from typing import Any, Literal

from immich_addons.immich_client import ImmichClient
from immich_addons.models import (
    AlbumSummary,
    AssetItem,
    ExifSummary,
    QueueQueryRequest,
    QueueQueryResponse,
    QueueSourcesResponse,
    TagItem,
)
from immich_addons.path_map import PathMapper
from immich_addons.xmp import resolve_sidecar_paths


def normalize_asset(raw: dict[str, Any], path_mapper: PathMapper) -> AssetItem:
    """Convert raw Immich AssetResponseDto JSON into normalized `AssetItem`."""
    exif_raw = raw.get("exifInfo") or {}
    original_path = str(raw.get("originalPath") or "")
    local_path = path_mapper.to_local(original_path) if original_path else None
    sidecars = [str(p) for p in resolve_sidecar_paths(local_path)] if local_path else []

    raw_type = str(raw.get("type") or "OTHER").upper()
    asset_type: Literal["IMAGE", "VIDEO", "AUDIO", "OTHER"] = (
        raw_type if raw_type in {"IMAGE", "VIDEO", "AUDIO"} else "OTHER"  # type: ignore[assignment]
    )

    rating_val = exif_raw.get("rating")
    parsed_rating = (
        int(rating_val) if isinstance(rating_val, (int, float)) and rating_val > 0 else None
    )

    tags = [
        TagItem(
            id=str(t["id"]),
            name=str(t.get("name") or t.get("value") or ""),
            value=str(t.get("value") or t.get("name") or ""),
            color=t.get("color"),
        )
        for t in (raw.get("tags") or [])
        if isinstance(t, dict) and "id" in t
    ]

    exif = ExifSummary(
        make=exif_raw.get("make"),
        model=exif_raw.get("model"),
        lens_model=exif_raw.get("lensModel"),
        f_number=exif_raw.get("fNumber"),
        exposure_time=exif_raw.get("exposureTime"),
        iso=exif_raw.get("iso"),
        focal_length=exif_raw.get("focalLength"),
        width=exif_raw.get("exifImageWidth") or raw.get("width"),
        height=exif_raw.get("exifImageHeight") or raw.get("height"),
        date_time_original=exif_raw.get("dateTimeOriginal") or raw.get("fileCreatedAt"),
        description=exif_raw.get("description"),
    )

    return AssetItem(
        id=str(raw["id"]),
        type=asset_type,
        original_file_name=str(raw.get("originalFileName") or ""),
        original_path=original_path,
        local_path=str(local_path) if local_path else None,
        sidecar_paths=sidecars,
        file_created_at=str(raw.get("fileCreatedAt") or ""),
        is_favorite=bool(raw.get("isFavorite", False)),
        visibility=str(raw.get("visibility") or "timeline"),
        rating=parsed_rating,
        duration=raw.get("duration"),
        tags=tags,
        exif=exif,
    )


class QueueService:
    """Fetches queue sources and builds filtered asset queues from Immich."""

    def __init__(self, client: ImmichClient, path_mapper: PathMapper) -> None:
        self.client = client
        self.path_mapper = path_mapper

    async def get_sources(self) -> QueueSourcesResponse:
        """Fetch albums, tags, and unique folder paths for queue selection."""
        albums_raw = await self.client.list_albums()
        tags_raw = await self.client.list_tags()
        folders = await self.client.list_folder_paths()

        albums = [
            AlbumSummary(
                id=str(a["id"]),
                album_name=str(a.get("albumName") or "Untitled"),
                asset_count=int(a.get("assetCount") or 0),
            )
            for a in albums_raw
        ]
        tags = [
            TagItem(
                id=str(t["id"]),
                name=str(t.get("name") or t.get("value") or ""),
                value=str(t.get("value") or t.get("name") or ""),
                color=t.get("color"),
            )
            for t in tags_raw
        ]
        return QueueSourcesResponse(albums=albums, tags=tags, folders=sorted(folders))

    async def query_queue(self, req: QueueQueryRequest) -> QueueQueryResponse:
        """Build a normalized triage queue for the requested source mode."""
        if req.mode == "album":
            if not req.album_id:
                raise ValueError("album_id is required when mode='album'")
            album = await self.client.get_album(req.album_id)
            raw_items = list(album.get("assets") or [])
            items = [normalize_asset(a, self.path_mapper) for a in raw_items]
            filtered = self._filter_and_sort_local(items, req)
            return self._paginate_local(filtered, req.page, req.size)

        if req.mode == "folder":
            if not req.folder_path:
                raise ValueError("folder_path is required when mode='folder'")
            raw_items = await self.client.list_folder_assets(req.folder_path)
            items = [normalize_asset(a, self.path_mapper) for a in raw_items]
            filtered = self._filter_and_sort_local(items, req)
            return self._paginate_local(filtered, req.page, req.size)

        payload: dict[str, Any] = {
            "withExif": True,
            "page": req.page,
            "size": req.size,
            "visibility": "timeline",
        }
        if req.media_type != "ALL":
            payload["type"] = req.media_type
        if req.taken_after:
            payload["takenAfter"] = req.taken_after
        if req.taken_before:
            payload["takenBefore"] = req.taken_before
        if req.tag_ids:
            payload["tagIds"] = req.tag_ids

        if req.mode == "search" and req.search_query:
            payload["query"] = req.search_query
            res = await self.client.search_smart(payload)
        else:
            payload["order"] = req.order
            if req.mode == "unrated" or req.unrated_only:
                payload["rating"] = None
            elif req.rating_filter is not None:
                payload["rating"] = req.rating_filter
            res = await self.client.search_metadata(payload)

        assets_block = res.get("assets") or {}
        raw_items = list(assets_block.get("items") or [])
        items = [normalize_asset(a, self.path_mapper) for a in raw_items]
        if req.mode == "unrated" or req.unrated_only:
            items = [i for i in items if i.rating is None]
        total = int(assets_block.get("total") or len(items))
        has_next = assets_block.get("nextPage") is not None
        return QueueQueryResponse(items=items, total=total, page=req.page, has_next=has_next)

    @staticmethod
    def _filter_and_sort_local(items: list[AssetItem], req: QueueQueryRequest) -> list[AssetItem]:
        out = items
        if req.media_type != "ALL":
            out = [a for a in out if a.type == req.media_type]
        if req.unrated_only:
            out = [a for a in out if a.rating is None]
        elif req.rating_filter is not None:
            out = [a for a in out if a.rating == req.rating_filter]
        if req.tag_ids:
            wanted = set(req.tag_ids)
            out = [a for a in out if wanted.intersection({t.id for t in a.tags})]
        out = sorted(out, key=lambda a: a.file_created_at, reverse=(req.order == "desc"))
        return out

    @staticmethod
    def _paginate_local(items: list[AssetItem], page: int, size: int) -> QueueQueryResponse:
        start = (page - 1) * size
        end = start + size
        return QueueQueryResponse(
            items=items[start:end],
            total=len(items),
            page=page,
            has_next=end < len(items),
        )
