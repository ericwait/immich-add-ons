"""FastAPI route definitions for immich-add-ons v0.1.0."""

from __future__ import annotations

from contextlib import suppress

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response

from immich_addons import __version__
from immich_addons.api.deps import (
    EMAIL_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    AuthContext,
    get_app_settings,
    get_auth_context,
    get_database,
    get_immich_client,
    get_path_mapper,
)
from immich_addons.config import Settings
from immich_addons.db import Database
from immich_addons.immich_client import ImmichApiError, ImmichClient
from immich_addons.models import (
    AssetActionRequest,
    AssetXmpResponse,
    HealthResponse,
    LoginRequest,
    QueueQueryRequest,
    QueueQueryResponse,
    QueueSourcesResponse,
    RatingUpdateRequest,
    SyncLogResponse,
    TagsUpdateRequest,
    TriageMutationResponse,
    UserProfile,
)
from immich_addons.path_map import PathMapper
from immich_addons.services.queue_service import QueueService
from immich_addons.services.triage_service import TriageService

router = APIRouter(prefix="/api")


@router.get("/health", response_model=HealthResponse, tags=["system"])
async def health(
    request: Request,
    settings: Settings = Depends(get_app_settings),
    path_mapper: PathMapper = Depends(get_path_mapper),
) -> HealthResponse:
    """Return service health and Immich connectivity status."""
    transport = getattr(request.app.state, "immich_transport", None)
    immich_version: str | None = None
    reachable = False
    async with ImmichClient(
        settings.normalized_immich_url,
        timeout=3.0,
        transport=transport,
    ) as client:
        try:
            ver = await client.server_version()
            if ver:
                immich_version = f"{ver.get('major')}.{ver.get('minor')}.{ver.get('patch')}"
                reachable = True
        except ImmichApiError:
            reachable = False
    return HealthResponse(
        status="ok",
        version=__version__,
        immich_url=settings.normalized_immich_url,
        immich_version=immich_version,
        immich_reachable=reachable,
        xmp_require_sidecar=settings.xmp_require_sidecar,
        path_mappings_count=len(path_mapper.mappings),
    )


@router.post("/auth/login", response_model=UserProfile, tags=["auth"])
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    settings: Settings = Depends(get_app_settings),
) -> UserProfile:
    """Authenticate against Immich and store the access token in an HttpOnly cookie."""
    transport = getattr(request.app.state, "immich_transport", None)
    async with ImmichClient(settings.normalized_immich_url, transport=transport) as client:
        res = await client.login(payload.email, payload.password)

    token = str(res["accessToken"])
    email = str(res.get("userEmail") or payload.email)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.app_cookie_secure,
        path="/",
    )
    response.set_cookie(
        key=EMAIL_COOKIE_NAME,
        value=email,
        httponly=True,
        samesite="lax",
        secure=settings.app_cookie_secure,
        path="/",
    )
    return UserProfile(
        user_id=str(res.get("userId") or ""),
        email=email,
        name=str(res.get("name") or email),
        is_admin=bool(res.get("isAdmin", False)),
    )


@router.post("/auth/logout", status_code=204, tags=["auth"])
async def logout(
    request: Request,
    response: Response,
    settings: Settings = Depends(get_app_settings),
) -> None:
    """Invalidate the Immich session token if present and clear auth cookies."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if token:
        transport = getattr(request.app.state, "immich_transport", None)
        async with ImmichClient(
            settings.normalized_immich_url,
            bearer_token=token,
            transport=transport,
        ) as client:
            with suppress(ImmichApiError):
                await client.logout()
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    response.delete_cookie(EMAIL_COOKIE_NAME, path="/")


@router.get("/auth/me", response_model=UserProfile, tags=["auth"])
async def me(client: ImmichClient = Depends(get_immich_client)) -> UserProfile:
    """Return the authenticated user's Immich profile."""
    profile = await client.get_my_user()
    return UserProfile(
        user_id=str(profile.get("id") or ""),
        email=str(profile.get("email") or ""),
        name=str(profile.get("name") or profile.get("email") or ""),
        is_admin=bool(profile.get("isAdmin", False)),
    )


@router.get("/queues/sources", response_model=QueueSourcesResponse, tags=["queues"])
async def queue_sources(
    client: ImmichClient = Depends(get_immich_client),
    path_mapper: PathMapper = Depends(get_path_mapper),
) -> QueueSourcesResponse:
    """List albums, tags, and unique folder paths for building queues."""
    service = QueueService(client, path_mapper)
    return await service.get_sources()


@router.post("/queues/query", response_model=QueueQueryResponse, tags=["queues"])
async def query_queue(
    payload: QueueQueryRequest,
    client: ImmichClient = Depends(get_immich_client),
    path_mapper: PathMapper = Depends(get_path_mapper),
) -> QueueQueryResponse:
    """Build a review queue from Immich according to the requested filter mode."""
    service = QueueService(client, path_mapper)
    try:
        return await service.query_queue(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/assets/{asset_id}/rating", response_model=TriageMutationResponse, tags=["triage"])
async def update_rating(
    asset_id: str,
    payload: RatingUpdateRequest,
    auth: AuthContext = Depends(get_auth_context),
    client: ImmichClient = Depends(get_immich_client),
    path_mapper: PathMapper = Depends(get_path_mapper),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_app_settings),
) -> TriageMutationResponse:
    """Update an asset's star rating (1-5 or null) in Immich and write XMP sidecar."""
    service = TriageService(
        client=client,
        path_mapper=path_mapper,
        db=db,
        user_email=auth.user_email,
        require_sidecar=settings.xmp_require_sidecar,
    )
    return await service.set_rating(asset_id, payload.rating)


@router.put("/assets/{asset_id}/tags", response_model=TriageMutationResponse, tags=["triage"])
async def update_tags(
    asset_id: str,
    payload: TagsUpdateRequest,
    auth: AuthContext = Depends(get_auth_context),
    client: ImmichClient = Depends(get_immich_client),
    path_mapper: PathMapper = Depends(get_path_mapper),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_app_settings),
) -> TriageMutationResponse:
    """Add or remove tags on an asset in Immich and write XMP sidecar."""
    service = TriageService(
        client=client,
        path_mapper=path_mapper,
        db=db,
        user_email=auth.user_email,
        require_sidecar=settings.xmp_require_sidecar,
    )
    return await service.update_tags(
        asset_id,
        add_tags=payload.add_tags,
        remove_tag_ids=payload.remove_tag_ids,
    )


@router.post("/assets/{asset_id}/action", response_model=TriageMutationResponse, tags=["triage"])
async def asset_action(
    asset_id: str,
    payload: AssetActionRequest,
    auth: AuthContext = Depends(get_auth_context),
    client: ImmichClient = Depends(get_immich_client),
    path_mapper: PathMapper = Depends(get_path_mapper),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_app_settings),
) -> TriageMutationResponse:
    """Apply pick, unpick, archive, unarchive, or trash action on an asset."""
    service = TriageService(
        client=client,
        path_mapper=path_mapper,
        db=db,
        user_email=auth.user_email,
        require_sidecar=settings.xmp_require_sidecar,
    )
    return await service.apply_action(asset_id, payload.action)


@router.get("/assets/{asset_id}/xmp", response_model=AssetXmpResponse, tags=["triage"])
async def inspect_asset_xmp(
    asset_id: str,
    auth: AuthContext = Depends(get_auth_context),
    client: ImmichClient = Depends(get_immich_client),
    path_mapper: PathMapper = Depends(get_path_mapper),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_app_settings),
) -> AssetXmpResponse:
    """Inspect resolved local path and XMP sidecar metadata for an asset."""
    service = TriageService(
        client=client,
        path_mapper=path_mapper,
        db=db,
        user_email=auth.user_email,
        require_sidecar=settings.xmp_require_sidecar,
    )
    return await service.inspect_xmp(asset_id)


@router.get("/assets/{asset_id}/media/{kind}", tags=["media"])
async def proxy_media(
    asset_id: str,
    kind: str,
    client: ImmichClient = Depends(get_immich_client),
) -> Response:
    """Proxy asset thumbnail, preview, original, or video stream from Immich."""
    if kind not in {"thumbnail", "preview", "original", "video"}:
        raise HTTPException(status_code=400, detail=f"Unsupported media kind '{kind}'")
    content, content_type = await client.fetch_media(asset_id, kind)
    return Response(
        content=content,
        media_type=content_type,
        headers={"Cache-Control": "private, max-age=300"},
    )


@router.get("/sync/log", response_model=SyncLogResponse, tags=["sync"])
async def sync_log(
    limit: int = Query(default=100, ge=1, le=500),
    _auth: AuthContext = Depends(get_auth_context),
    db: Database = Depends(get_database),
) -> SyncLogResponse:
    """Return recent Immich + XMP sync audit log entries."""
    return SyncLogResponse(entries=db.list_sync_events(limit=limit))
