"""Guardian tests for IMMICH_PATH_MAP resolution and traversal protection."""

from __future__ import annotations

from pathlib import Path

import pytest

from immich_addons.path_map import PathMapper


def test_longest_prefix_wins(tmp_path: Path) -> None:
    general_root = tmp_path / "general"
    specific_root = tmp_path / "specific"
    mapper = PathMapper.parse(f"/external={general_root},/external/2026={specific_root}")

    resolved = mapper.to_local("/external/2026/trip/IMG_0001.CR3")
    assert resolved == (specific_root / "trip" / "IMG_0001.CR3").resolve()


def test_unmapped_path_returns_none(tmp_path: Path) -> None:
    mapper = PathMapper.parse(f"/external={tmp_path}")
    assert mapper.to_local("/other/volume/IMG_0001.JPG") is None


def test_blocks_path_traversal(tmp_path: Path) -> None:
    mapper = PathMapper.parse(f"/external={tmp_path / 'photos'}")
    with pytest.raises(ValueError, match="traversal"):
        mapper.to_local("/external/../../etc/passwd")


def test_invalid_mapping_format_raises() -> None:
    with pytest.raises(ValueError, match="Invalid IMMICH_PATH_MAP entry"):
        PathMapper.parse("/external_without_equals")
