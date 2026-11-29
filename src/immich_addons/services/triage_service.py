"""Triage service coordinating Immich mutations and mandatory XMP sidecar writes."""

from __future__ import annotations

from immich_addons.db import Database
from immich_addons.immich_client import ImmichClient
from immich_addons.models import (
    AssetActionType,
    AssetItem,
    AssetXmpResponse,
    TriageMutationResponse,
    XmpInspectItem,
    XmpSyncResult,
)
from immich_addons.path_map import PathMapper
from immich_addons.services.queue_service import normalize_asset
from immich_addons.xmp import XmpMetadata, read_xmp, resolve_sidecar_paths, write_xmp_atomic


class XmpSyncError(Exception):
    """Raised when mandatory XMP sidecar sync cannot complete."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class TriageService:
    """Applies rating, tag, and triage actions across Immich and disk XMP."""

    def __init__(
        self,
        *,
        client: ImmichClient,
        path_mapper: PathMapper,
        db: Database,
        user_email: str,
        require_sidecar: bool,
    ) -> None:
        self.client = client
        self.path_mapper = path_mapper
        self.db = db
        self.user_email = user_email
        self.require_sidecar = require_sidecar

    async def set_rating(self, asset_id: str, rating: int | None) -> TriageMutationResponse:
        """Update star rating (1-5 or None) in Immich and write XMP sidecar."""
        await self.client.update_asset(asset_id, rating=rating)
        updated_raw = await self.client.get_asset(asset_id)
        asset = normalize_asset(updated_raw, self.path_mapper)
        xmp_result = self._sync_asset_xmp(asset, operation=f"rating:{rating or 0}")
        return TriageMutationResponse(asset=asset, xmp=xmp_result)

    async def update_tags(
        self,
        asset_id: str,
        *,
        add_tags: list[str],
        remove_tag_ids: list[str],
    ) -> TriageMutationResponse:
        """Add/remove tags on an asset in Immich and write XMP sidecar."""
        cleaned_adds = [t.strip() for t in add_tags if t.strip()]
        if cleaned_adds:
            upserted = await self.client.upsert_tags(cleaned_adds)
            for tag in upserted:
                tag_id = str(tag["id"])
                await self.client.tag_assets(tag_id, [asset_id])

        for tag_id in remove_tag_ids:
            if tag_id.strip():
                await self.client.untag_assets(tag_id.strip(), [asset_id])

        updated_raw = await self.client.get_asset(asset_id)
        asset = normalize_asset(updated_raw, self.path_mapper)
        xmp_result = self._sync_asset_xmp(asset, operation="tags:update")
        return TriageMutationResponse(asset=asset, xmp=xmp_result)

    async def apply_action(self, asset_id: str, action: AssetActionType) -> TriageMutationResponse:
        """Apply pick/unpick/archive/unarchive/trash in Immich and sync XMP."""
        if action == "trash":
            existing_raw = await self.client.get_asset(asset_id)
            asset = normalize_asset(existing_raw, self.path_mapper)
            await self.client.delete_assets([asset_id], force=False)
            asset = asset.model_copy(update={"visibility": "trash"})
            self.db.record_sync_event(
                user_email=self.user_email,
                asset_id=asset_id,
                operation="action:trash",
                immich_status="ok",
                xmp_paths=[],
                xmp_status="skipped",
                detail="Asset moved to Immich trash",
            )
            return TriageMutationResponse(
                asset=asset,
                xmp=XmpSyncResult(
                    required=self.require_sidecar,
                    status="skipped",
                    sidecar_paths=[],
                    detail="Asset moved to Immich trash",
                ),
            )

        if action == "pick":
            await self.client.update_asset(asset_id, is_favorite=True)
        elif action == "unpick":
            await self.client.update_asset(asset_id, is_favorite=False)
        elif action == "archive":
            await self.client.update_asset(asset_id, visibility="archive")
        elif action == "unarchive":
            await self.client.update_asset(asset_id, visibility="timeline")

        updated_raw = await self.client.get_asset(asset_id)
        asset = normalize_asset(updated_raw, self.path_mapper)
        xmp_result = self._sync_asset_xmp(asset, operation=f"action:{action}")
        return TriageMutationResponse(asset=asset, xmp=xmp_result)

    async def inspect_xmp(self, asset_id: str) -> AssetXmpResponse:
        """Inspect mapped local path and existing XMP sidecars for an asset."""
        raw = await self.client.get_asset(asset_id)
        asset = normalize_asset(raw, self.path_mapper)
        local_path = self.path_mapper.to_local(asset.original_path) if asset.original_path else None
        if local_path is None:
            return AssetXmpResponse(
                asset_id=asset.id,
                original_path=asset.original_path,
                local_path=None,
                sidecars=[],
            )
        items: list[XmpInspectItem] = []
        for path in resolve_sidecar_paths(local_path):
            if path.exists():
                parsed = read_xmp(path)
                items.append(
                    XmpInspectItem(
                        path=str(path),
                        exists=True,
                        rating=parsed.rating,
                        tags=parsed.tags,
                        description=parsed.description,
                        label=parsed.label,
                    )
                )
            else:
                items.append(XmpInspectItem(path=str(path), exists=False))
        return AssetXmpResponse(
            asset_id=asset.id,
            original_path=asset.original_path,
            local_path=str(local_path),
            sidecars=items,
        )

    def _sync_asset_xmp(self, asset: AssetItem, *, operation: str) -> XmpSyncResult:
        try:
            local_path = (
                self.path_mapper.to_local(asset.original_path) if asset.original_path else None
            )
        except ValueError as exc:
            return self._handle_xmp_failure(asset, operation, str(exc))

        if local_path is None:
            msg = (
                f"Cannot write XMP sidecar for '{asset.original_path}': no prefix in "
                "IMMICH_PATH_MAP matched this path."
            )
            return self._handle_xmp_failure(asset, operation, msg)

        if not local_path.parent.exists():
            msg = (
                f"Cannot write XMP sidecar for '{asset.original_path}': mapped directory "
                f"'{local_path.parent}' does not exist."
            )
            return self._handle_xmp_failure(asset, operation, msg)

        sidecar_paths = resolve_sidecar_paths(local_path)
        tag_values = [t.value or t.name for t in asset.tags]
        xmp_meta = XmpMetadata(
            rating=asset.rating,
            tags=tag_values,
            description=asset.exif.description,
            label="Pick" if asset.is_favorite else None,
        )

        written_paths: list[str] = []
        try:
            for sidecar in sidecar_paths:
                write_xmp_atomic(sidecar, xmp_meta)
                written_paths.append(str(sidecar))
        except OSError as exc:
            return self._handle_xmp_failure(
                asset, operation, f"Failed writing XMP sidecar for '{local_path}': {exc}"
            )

        self.db.record_sync_event(
            user_email=self.user_email,
            asset_id=asset.id,
            operation=operation,
            immich_status="ok",
            xmp_paths=written_paths,
            xmp_status="written",
            detail=f"Wrote {len(written_paths)} sidecar file(s)",
        )
        return XmpSyncResult(
            required=self.require_sidecar,
            status="written",
            sidecar_paths=written_paths,
            detail=f"Synced {len(written_paths)} sidecar file(s)",
        )

    def _handle_xmp_failure(self, asset: AssetItem, operation: str, message: str) -> XmpSyncResult:
        if not self.require_sidecar:
            self.db.record_sync_event(
                user_email=self.user_email,
                asset_id=asset.id,
                operation=operation,
                immich_status="ok",
                xmp_paths=[],
                xmp_status="skipped",
                detail=message,
            )
            return XmpSyncResult(
                required=False,
                status="skipped",
                sidecar_paths=[],
                detail=message,
            )

        self.db.record_sync_event(
            user_email=self.user_email,
            asset_id=asset.id,
            operation=operation,
            immich_status="ok",
            xmp_paths=[],
            xmp_status="failed",
            detail=message,
        )
        raise XmpSyncError(message)
