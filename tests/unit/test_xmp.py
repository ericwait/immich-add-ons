"""Guardian tests for Lightroom- and Immich-compatible XMP sidecar handling."""

from __future__ import annotations

from pathlib import Path

from lxml import etree

from immich_addons.xmp import XmpMetadata, read_xmp, resolve_sidecar_paths, write_xmp_atomic


def test_creates_lightroom_basename_xmp_and_roundtrips(tmp_path: Path) -> None:
    media = tmp_path / "IMG_1024.CR3"
    sidecars = resolve_sidecar_paths(media)
    assert sidecars == [tmp_path / "IMG_1024.xmp"]

    meta = XmpMetadata(
        rating=5,
        tags=["portfolio/landscape", "utah"],
        description="Sunset over canyon",
        label="Pick",
    )
    write_xmp_atomic(sidecars[0], meta)
    parsed = read_xmp(sidecars[0])

    assert parsed.rating == 5
    assert parsed.tags == ["portfolio/landscape", "utah"]
    assert parsed.description == "Sunset over canyon"
    assert parsed.label == "Pick"


def test_preserves_existing_adobe_crs_and_exif_fields(tmp_path: Path) -> None:
    xmp_path = tmp_path / "DSC_0001.xmp"
    xmp_path.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
  <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
    <rdf:Description rdf:about=""
      xmlns:xmp="http://ns.adobe.com/xap/1.0/"
      xmlns:crs="http://ns.adobe.com/camera-raw-settings/1.0/"
      xmp:Rating="2"
      crs:Exposure2012="+0.65"
      crs:Contrast2012="+12" />
  </rdf:RDF>
</x:xmpmeta>
""",
        encoding="utf-8",
    )

    write_xmp_atomic(xmp_path, XmpMetadata(rating=4, tags=["keep/family"]))
    parsed = read_xmp(xmp_path)
    assert parsed.rating == 4
    assert parsed.tags == ["keep/family"]

    raw_tree = etree.parse(str(xmp_path))
    desc = raw_tree.find(".//{http://www.w3.org/1999/02/22-rdf-syntax-ns#}Description")
    assert desc is not None
    assert desc.get("{http://ns.adobe.com/camera-raw-settings/1.0/}Exposure2012") == "+0.65"
    assert desc.get("{http://ns.adobe.com/camera-raw-settings/1.0/}Contrast2012") == "+12"


def test_dual_syncs_legacy_original_xmp_when_already_present(tmp_path: Path) -> None:
    media = tmp_path / "CLIP_0042.MP4"
    legacy_xmp = tmp_path / "CLIP_0042.MP4.xmp"
    legacy_xmp.write_text("<x:xmpmeta xmlns:x='adobe:ns:meta/'/>", encoding="utf-8")

    sidecars = resolve_sidecar_paths(media)
    assert sidecars == [tmp_path / "CLIP_0042.xmp", legacy_xmp]


def test_clear_rating_writes_zero_and_parses_none(tmp_path: Path) -> None:
    xmp_path = tmp_path / "IMG_9999.xmp"
    write_xmp_atomic(xmp_path, XmpMetadata(rating=None, tags=[]))

    raw = xmp_path.read_text(encoding="utf-8")
    assert 'xmp:Rating="0"' in raw
    assert read_xmp(xmp_path).rating is None
