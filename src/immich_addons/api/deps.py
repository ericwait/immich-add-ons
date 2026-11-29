"""FastAPI dependency providers for settings, DB, auth, and Immich clients."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass

from fastapi import Cookie, Depends, Header, HTTPException, Request

from immich_addons.config import Settings
from immich_addons.db import Database
from immich_addons.immich_client import ImmichClient
from immich_addons.path_map import PathMapper

SESSION_COOKIE_NAME = "immich_addons_token"
EMAIL_COOKIE_NAME = "immich_addons_email"


@dataclass(frozen=True)
class AuthContext:
    """Resolved per-request Immich authentication credentials."""

    token: str
    user_email: str


def get_app_settings(request: Request) -> Settings:
    """Return Settings attached to FastAPI app.state."""
    return request.app.state.settings


def get_database(request: Request) -> Database:
    """Return Database attached to FastAPI app.state."""
    return request.app.state.db


def get_path_mapper(request: Request) -> PathMapper:
    """Return PathMapper attached to FastAPI app.state."""
    return request.app.state.path_mapper


def get_auth_context(
    authorization: str | None = Header(default=None),
    token_cookie: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    email_cookie: str | None = Cookie(default=None, alias=EMAIL_COOKIE_NAME),
) -> AuthContext:
    """Extract the caller's Immich token from Authorization header or HttpOnly cookie."""
    token: str | None = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    elif token_cookie:
        token = token_cookie.strip()

    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated with Immich")
    return AuthContext(token=token, user_email=email_cookie or "immich-user")


async def get_immich_client(
    request: Request,
    auth: AuthContext = Depends(get_auth_context),
    settings: Settings = Depends(get_app_settings),
) -> AsyncIterator[ImmichClient]:
    """Yield an authenticated `ImmichClient` scoped to the caller's token."""
    transport = getattr(request.app.state, "immich_transport", None)
    client = ImmichClient(
        settings.normalized_immich_url,
        bearer_token=auth.token,
        transport=transport,
    )
    try:
        yield client
    finally:
        await client.close()
