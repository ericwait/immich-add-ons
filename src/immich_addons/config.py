"""Application settings loaded from environment / .env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for immich-add-ons."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    immich_url: str = Field(default="http://localhost:2283")
    immich_api_key: str = Field(default="")
    immich_path_map: str = Field(default="")
    addons_db_path: Path = Field(default=Path("data/immich-addons.db"))
    xmp_require_sidecar: bool = Field(default=True)
    app_host: str = Field(default="0.0.0.0")
    app_port: int = Field(default=8080)
    app_cookie_secure: bool = Field(default=False)
    web_dist_dir: Path = Field(default=Path("web/dist"))

    @property
    def normalized_immich_url(self) -> str:
        """Return Immich base URL without a trailing slash."""
        return self.immich_url.rstrip("/")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings."""
    return Settings()
