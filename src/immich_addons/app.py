"""FastAPI application factory for immich-add-ons."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from immich_addons import __version__
from immich_addons.api.routes import router
from immich_addons.config import Settings, get_settings
from immich_addons.db import Database
from immich_addons.immich_client import ImmichApiError
from immich_addons.path_map import PathMapper
from immich_addons.services.triage_service import XmpSyncError


def create_app(
    settings: Settings | None = None,
    *,
    immich_transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    resolved_settings = settings or get_settings()
    db = Database(resolved_settings.addons_db_path)
    path_mapper = PathMapper.parse(resolved_settings.immich_path_map)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        db.migrate()
        yield

    app = FastAPI(
        title="immich-add-ons",
        version=__version__,
        description="Modular open-source companion suite for Immich.",
        lifespan=lifespan,
    )
    app.state.settings = resolved_settings
    app.state.db = db
    app.state.path_mapper = path_mapper
    app.state.immich_transport = immich_transport

    @app.exception_handler(ImmichApiError)
    async def _immich_error_handler(_req: Request, exc: ImmichApiError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    @app.exception_handler(XmpSyncError)
    async def _xmp_error_handler(_req: Request, exc: XmpSyncError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": exc.message})

    app.include_router(router)

    web_dist = resolved_settings.web_dist_dir
    index_html = web_dist / "index.html"
    if index_html.is_file():
        assets_dir = web_dist / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="web-assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        async def spa_fallback(full_path: str) -> FileResponse:
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="API endpoint not found")
            candidate = (web_dist / full_path).resolve()
            if full_path and candidate.is_file() and candidate.is_relative_to(web_dist.resolve()):
                return FileResponse(candidate)
            return FileResponse(index_html)

    return app
