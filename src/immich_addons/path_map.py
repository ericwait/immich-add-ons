"""Path translation between Immich server paths and local/container mounts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PurePosixPath


@dataclass(frozen=True)
class PathMapping:
    """Single Immich-prefix to local-filesystem-prefix mapping."""

    immich_prefix: str
    local_root: Path


class PathMapper:
    """Resolve Immich `originalPath` strings to local Paths safely."""

    def __init__(self, mappings: list[PathMapping]) -> None:
        # Match most specific (longest) Immich prefix first.
        self.mappings = sorted(
            mappings,
            key=lambda m: len(m.immich_prefix),
            reverse=True,
        )

    @classmethod
    def parse(cls, raw: str) -> PathMapper:
        """Parse comma-separated `immich_prefix=local_prefix` pairs."""
        mappings: list[PathMapping] = []
        for chunk in raw.split(","):
            entry = chunk.strip()
            if not entry:
                continue
            if "=" not in entry:
                raise ValueError(
                    f"Invalid IMMICH_PATH_MAP entry '{entry}'; "
                    "expected 'immich_prefix=local_prefix'"
                )
            immich_raw, local_raw = entry.split("=", 1)
            immich_norm = _normalize_immich_prefix(immich_raw)
            local_root = Path(local_raw.strip()).resolve()
            mappings.append(PathMapping(immich_prefix=immich_norm, local_root=local_root))
        return cls(mappings)

    def to_local(self, immich_path: str) -> Path | None:
        """Map an Immich POSIX path to a local Path, or None if unmapped.

        Raises ValueError if the relative tail attempts directory traversal.
        """
        norm_path = immich_path.replace("\\", "/").strip()
        for mapping in self.mappings:
            prefix = mapping.immich_prefix
            if norm_path == prefix:
                return mapping.local_root
            prefix_slash = prefix if prefix == "/" else f"{prefix}/"
            if norm_path.startswith(prefix_slash):
                rel_str = norm_path[len(prefix_slash) :]
                rel_parts = PurePosixPath(rel_str).parts
                if ".." in rel_parts or rel_str.startswith("/"):
                    raise ValueError(f"Unsafe path traversal in Immich path: {immich_path}")
                candidate = (mapping.local_root.joinpath(*rel_parts)).resolve()
                try:
                    candidate.relative_to(mapping.local_root)
                except ValueError as exc:
                    raise ValueError(
                        f"Resolved path '{candidate}' escapes root '{mapping.local_root}'"
                    ) from exc
                return candidate
        return None


def _normalize_immich_prefix(raw: str) -> str:
    cleaned = raw.strip().replace("\\", "/")
    if not cleaned:
        raise ValueError("Empty Immich path prefix in IMMICH_PATH_MAP")
    if cleaned != "/":
        cleaned = cleaned.rstrip("/")
    return cleaned
