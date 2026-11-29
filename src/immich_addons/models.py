"""Pydantic schemas for immich-add-ons HTTP API and services."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health and server connection summary."""

    status: Literal["ok"]
    version: str
    immich_url: str
    immich_version: str | None = None
    immich_reachable: bool
    xmp_require_sidecar: bool
    path_mappings_count: int


class LoginRequest(BaseModel):
    """Immich credential login payload."""

    email: str = Field(min_length=1)
    password: str = Field(min_length=1)


class UserProfile(BaseModel):
    """Authenticated Immich user info."""

    user_id: str
    email: str
    name: str
    is_admin: bool = False


class TagItem(BaseModel):
    """Normalized Immich tag."""

    id: str
    name: str
    value: str
    color: str | None = None


class ExifSummary(BaseModel):
    """Selected EXIF fields surfaced in the triage inspector."""

    make: str | None = None
    model: str | None = None
    lens_model: str | None = None
    f_number: float | None = None
    exposure_time: str | None = None
    iso: int | None = None
    focal_length: float | None = None
    width: int | None = None
    height: int | None = None
    date_time_original: str | None = None
    description: str | None = None


class AssetItem(BaseModel):
    """Normalized Immich asset returned by queues and triage mutations."""

    id: str
    type: Literal["IMAGE", "VIDEO", "AUDIO", "OTHER"]
    original_file_name: str
    original_path: str
    local_path: str | None = None
    sidecar_paths: list[str] = Field(default_factory=list)
    file_created_at: str
    is_favorite: bool = False
    visibility: str = "timeline"
    rating: int | None = Field(default=None, ge=1, le=5)
    duration: str | None = None
    tags: list[TagItem] = Field(default_factory=list)
    exif: ExifSummary = Field(default_factory=ExifSummary)


class AlbumSummary(BaseModel):
    """Immich album summary for queue selection."""

    id: str
    album_name: str
    asset_count: int


class QueueSourcesResponse(BaseModel):
    """Available albums, tags, and unique folder paths for queue builders."""

    albums: list[AlbumSummary]
    tags: list[TagItem]
    folders: list[str]


QueueMode = Literal["unrated", "album", "folder", "date_range", "search"]
MediaTypeFilter = Literal["ALL", "IMAGE", "VIDEO"]


class QueueQueryRequest(BaseModel):
    """Criteria for building a triage review queue."""

    mode: QueueMode = "unrated"
    media_type: MediaTypeFilter = "ALL"
    order: Literal["desc", "asc"] = "desc"
    album_id: str | None = None
    folder_path: str | None = None
    taken_after: str | None = None
    taken_before: str | None = None
    search_query: str | None = None
    tag_ids: list[str] = Field(default_factory=list)
    rating_filter: int | None = Field(default=None, ge=1, le=5)
    unrated_only: bool = False
    page: int = Field(default=1, ge=1)
    size: int = Field(default=100, ge=1, le=500)


class QueueQueryResponse(BaseModel):
    """Queue items and pagination metadata."""

    items: list[AssetItem]
    total: int
    page: int
    has_next: bool


class XmpSyncResult(BaseModel):
    """Outcome of sidecar write-back for a mutation."""

    required: bool
    status: Literal["written", "skipped", "failed"]
    sidecar_paths: list[str] = Field(default_factory=list)
    detail: str = ""


class RatingUpdateRequest(BaseModel):
    """Set star rating (1-5) or clear rating (null)."""

    rating: int | None = Field(default=None, ge=1, le=5)


class TagsUpdateRequest(BaseModel):
    """Add tag names (upsert-on-demand) and/or remove tag IDs on an asset."""

    add_tags: list[str] = Field(default_factory=list)
    remove_tag_ids: list[str] = Field(default_factory=list)


AssetActionType = Literal["pick", "unpick", "archive", "unarchive", "trash"]


class AssetActionRequest(BaseModel):
    """Quick triage action applied to an asset."""

    action: AssetActionType


class TriageMutationResponse(BaseModel):
    """Combined Immich asset state and XMP sidecar sync outcome."""

    asset: AssetItem
    xmp: XmpSyncResult


class XmpInspectItem(BaseModel):
    """Parsed contents of a single XMP sidecar file on disk."""

    path: str
    exists: bool
    rating: int | None = None
    tags: list[str] = Field(default_factory=list)
    description: str | None = None
    label: str | None = None


class AssetXmpResponse(BaseModel):
    """Inspection result for an asset's mapped path and XMP sidecar files."""

    asset_id: str
    original_path: str
    local_path: str | None = None
    sidecars: list[XmpInspectItem] = Field(default_factory=list)


class SyncLogEntry(BaseModel):
    """Single persisted sync audit row."""

    id: int
    created_at: str
    user_email: str
    asset_id: str
    operation: str
    immich_status: str
    xmp_paths: list[str]
    xmp_status: str
    detail: str


class SyncLogResponse(BaseModel):
    """Recent sync log entries."""

    entries: list[SyncLogEntry]
