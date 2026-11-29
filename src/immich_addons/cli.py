"""Typer CLI entry point for immich-add-ons."""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
import uvicorn

from immich_addons import __version__
from immich_addons.config import get_settings
from immich_addons.db import Database
from immich_addons.immich_client import ImmichApiError, ImmichClient
from immich_addons.path_map import PathMapper
from immich_addons.xmp import read_xmp

app = typer.Typer(
    name="immich-addons",
    help="Modular companion CLI and web server for Immich.",
    no_args_is_help=True,
)
xmp_app = typer.Typer(help="Inspect and manage XMP sidecar files.")
app.add_typer(xmp_app, name="xmp")


@app.command()
def version() -> None:
    """Print the installed immich-add-ons version."""
    typer.echo(__version__)


@app.command()
def migrate() -> None:
    """Apply pending SQLite schema migrations idempotently."""
    settings = get_settings()
    db = Database(settings.addons_db_path)
    applied = db.migrate()
    if applied:
        typer.echo(f"Applied migrations {applied} to {settings.addons_db_path}")
    else:
        typer.echo(f"Database up to date at {settings.addons_db_path}")


@app.command()
def serve(
    host: str | None = typer.Option(None, help="Bind host (defaults to APP_HOST)."),
    port: int | None = typer.Option(None, help="Bind port (defaults to APP_PORT)."),
    reload: bool = typer.Option(False, help="Enable auto-reload for local development."),
) -> None:
    """Start the FastAPI server and built web UI."""
    settings = get_settings()
    uvicorn.run(
        "immich_addons.app:create_app",
        factory=True,
        host=host or settings.app_host,
        port=port or settings.app_port,
        reload=reload,
    )


@app.command()
def doctor() -> None:
    """Check Immich reachability, SQLite database, and configured path mappings."""
    settings = get_settings()
    mapper = PathMapper.parse(settings.immich_path_map)
    typer.echo(f"Version: {__version__}")
    typer.echo(f"Database: {settings.addons_db_path}")
    typer.echo(f"Immich URL: {settings.normalized_immich_url}")
    typer.echo(f"XMP required: {settings.xmp_require_sidecar}")

    async def _check_immich() -> str | None:
        async with ImmichClient(settings.normalized_immich_url, timeout=3.0) as client:
            try:
                ver = await client.server_version()
                return f"{ver.get('major')}.{ver.get('minor')}.{ver.get('patch')}"
            except ImmichApiError:
                return None

    immich_ver = asyncio.run(_check_immich())
    typer.echo(f"Immich reachable: {'yes (' + immich_ver + ')' if immich_ver else 'no'}")
    for mapping in mapper.mappings:
        exists = mapping.local_root.exists()
        typer.echo(
            f"Path map: {mapping.immich_prefix} -> {mapping.local_root} "
            f"({'exists' if exists else 'MISSING'})"
        )


@xmp_app.command("inspect")
def xmp_inspect(path: Path = typer.Argument(..., exists=True, dir_okay=False)) -> None:
    """Parse an `.xmp` sidecar file and print its synchronized metadata."""
    meta = read_xmp(path)
    typer.echo(f"File: {path}")
    typer.echo(f"Rating: {meta.rating if meta.rating is not None else 0}")
    typer.echo(f"Label: {meta.label or '-'}")
    typer.echo(f"Tags: {', '.join(meta.tags) if meta.tags else '-'}")
    typer.echo(f"Description: {meta.description or '-'}")
