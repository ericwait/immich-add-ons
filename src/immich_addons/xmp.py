"""Pure-Python Lightroom- and Immich-compatible XMP sidecar engine."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from lxml import etree

X_NS = "adobe:ns:meta/"
RDF_NS = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
XMP_NS = "http://ns.adobe.com/xap/1.0/"
DC_NS = "http://purl.org/dc/elements/1.1/"
LR_NS = "http://ns.adobe.com/lightroom/1.0/"
DIGIKAM_NS = "http://www.digikam.org/ns/1.0/"
XML_NS = "http://www.w3.org/XML/1998/namespace"

NSMAP = {
    "x": X_NS,
    "rdf": RDF_NS,
    "xmp": XMP_NS,
    "dc": DC_NS,
    "lr": LR_NS,
    "digiKam": DIGIKAM_NS,
}


@dataclass(frozen=True)
class XmpMetadata:
    """Normalized XMP metadata synchronized between Immich and disk sidecars."""

    rating: int | None = None
    tags: list[str] = field(default_factory=list)
    description: str | None = None
    label: str | None = None


def resolve_sidecar_paths(media_path: Path) -> list[Path]:
    """Return all sidecar paths to keep in sync for a media file.

    Primary path is Lightroom's `<basename>.xmp` (also read by Immich's
    `getSidecarCandidates`). If Immich's legacy `<originalPath>.xmp` already
    exists on disk, return both so neither Lightroom nor Immich sees stale data.
    """
    primary = media_path.with_suffix(".xmp")
    original_xmp = Path(f"{media_path}.xmp")
    paths = [primary]
    if original_xmp != primary and original_xmp.exists():
        paths.append(original_xmp)
    return paths


def read_xmp(path: Path) -> XmpMetadata:
    """Parse an existing `.xmp` sidecar into `XmpMetadata`."""
    parser = etree.XMLParser(remove_blank_text=False, resolve_entities=False, no_network=True)
    tree = etree.parse(str(path), parser)
    desc = _find_description(tree.getroot())
    if desc is None:
        return XmpMetadata()

    rating: int | None = None
    raw_rating = desc.get(f"{{{XMP_NS}}}Rating")
    if raw_rating is None:
        rating_el = desc.find(f"{{{XMP_NS}}}Rating")
        if rating_el is not None and rating_el.text:
            raw_rating = rating_el.text.strip()
    if raw_rating is not None and raw_rating.strip() != "":
        parsed_rating = int(float(raw_rating.strip()))
        rating = parsed_rating if parsed_rating > 0 else None

    label = desc.get(f"{{{XMP_NS}}}Label")
    if label is None:
        label_el = desc.find(f"{{{XMP_NS}}}Label")
        if label_el is not None and label_el.text:
            label = label_el.text.strip()

    tags: list[str] = []
    hier_el = desc.find(f"{{{LR_NS}}}hierarchicalSubject/{{{RDF_NS}}}Bag")
    if hier_el is not None:
        for li in hier_el.findall(f"{{{RDF_NS}}}li"):
            if li.text and li.text.strip():
                tags.append(li.text.strip().replace("|", "/"))
    if not tags:
        dk_el = desc.find(f"{{{DIGIKAM_NS}}}TagsList/{{{RDF_NS}}}Seq")
        if dk_el is not None:
            for li in dk_el.findall(f"{{{RDF_NS}}}li"):
                if li.text and li.text.strip():
                    tags.append(li.text.strip())
    if not tags:
        subj_el = desc.find(f"{{{DC_NS}}}subject/{{{RDF_NS}}}Bag")
        if subj_el is not None:
            for li in subj_el.findall(f"{{{RDF_NS}}}li"):
                if li.text and li.text.strip():
                    tags.append(li.text.strip())

    description: str | None = None
    desc_alt = desc.find(f"{{{DC_NS}}}description/{{{RDF_NS}}}Alt")
    if desc_alt is not None:
        desc_li = desc_alt.find(f"{{{RDF_NS}}}li")
        if desc_li is not None and desc_li.text is not None:
            description = desc_li.text

    return XmpMetadata(rating=rating, tags=tags, description=description, label=label)


def write_xmp_atomic(path: Path, metadata: XmpMetadata) -> Path:
    """Create or update an `.xmp` sidecar atomically, preserving existing edits."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        parser = etree.XMLParser(remove_blank_text=False, resolve_entities=False, no_network=True)
        tree = etree.parse(str(path), parser)
        root = tree.getroot()
    else:
        root = etree.Element(f"{{{X_NS}}}xmpmeta", nsmap={"x": X_NS})
        rdf = etree.SubElement(root, f"{{{RDF_NS}}}RDF", nsmap={"rdf": RDF_NS})
        etree.SubElement(
            rdf,
            f"{{{RDF_NS}}}Description",
            attrib={f"{{{RDF_NS}}}about": ""},
            nsmap={k: v for k, v in NSMAP.items() if k not in {"x", "rdf"}},
        )

    desc = _ensure_description(root)

    # XMP Rating: Lightroom and Immich expect 0 when unrated, 1-5 when rated.
    rating_value = str(metadata.rating if metadata.rating and metadata.rating > 0 else 0)
    desc.set(f"{{{XMP_NS}}}Rating", rating_value)
    _remove_child(desc, f"{{{XMP_NS}}}Rating")

    # Label (e.g. "Pick" / cleared)
    _remove_child(desc, f"{{{XMP_NS}}}Label")
    if metadata.label:
        desc.set(f"{{{XMP_NS}}}Label", metadata.label)
    elif f"{{{XMP_NS}}}Label" in desc.attrib:
        del desc.attrib[f"{{{XMP_NS}}}Label"]

    # Tags: write dc:subject (leaf names), lr:hierarchicalSubject (|), digiKam:TagsList (/)
    normalized_tags = _dedupe_tags(metadata.tags)
    _set_tag_containers(desc, normalized_tags)

    # Description: only overwrite when explicitly provided (None leaves existing untouched).
    if metadata.description is not None:
        _set_dc_description(desc, metadata.description)

    etree.indent(root, space=" ")
    xml_bytes = etree.tostring(
        root,
        encoding="utf-8",
        xml_declaration=True,
        pretty_print=True,
    )

    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(xml_bytes)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return path


def _find_description(root: etree._Element) -> etree._Element | None:
    if root.tag == f"{{{RDF_NS}}}Description":
        return root
    return root.find(f".//{{{RDF_NS}}}Description")


def _ensure_description(root: etree._Element) -> etree._Element:
    desc = _find_description(root)
    if desc is not None:
        return desc
    rdf = root.find(f".//{{{RDF_NS}}}RDF")
    if rdf is None:
        rdf = etree.SubElement(root, f"{{{RDF_NS}}}RDF")
    return etree.SubElement(
        rdf,
        f"{{{RDF_NS}}}Description",
        attrib={f"{{{RDF_NS}}}about": ""},
    )


def _remove_child(parent: etree._Element, tag: str) -> None:
    for child in parent.findall(tag):
        parent.remove(child)


def _dedupe_tags(raw_tags: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for tag in raw_tags:
        cleaned = tag.strip().replace("\\", "/")
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            result.append(cleaned)
    return result


def _set_tag_containers(desc: etree._Element, tags: list[str]) -> None:
    _remove_child(desc, f"{{{DC_NS}}}subject")
    _remove_child(desc, f"{{{LR_NS}}}hierarchicalSubject")
    _remove_child(desc, f"{{{DIGIKAM_NS}}}TagsList")

    if not tags:
        return

    leaf_names: list[str] = []
    leaf_seen: set[str] = set()
    for tag in tags:
        leaf = tag.split("/")[-1].strip()
        if leaf and leaf not in leaf_seen:
            leaf_seen.add(leaf)
            leaf_names.append(leaf)

    subj = etree.SubElement(desc, f"{{{DC_NS}}}subject")
    subj_bag = etree.SubElement(subj, f"{{{RDF_NS}}}Bag")
    for leaf in leaf_names:
        li = etree.SubElement(subj_bag, f"{{{RDF_NS}}}li")
        li.text = leaf

    hier = etree.SubElement(desc, f"{{{LR_NS}}}hierarchicalSubject")
    hier_bag = etree.SubElement(hier, f"{{{RDF_NS}}}Bag")
    for tag in tags:
        li = etree.SubElement(hier_bag, f"{{{RDF_NS}}}li")
        li.text = tag.replace("/", "|")

    dk = etree.SubElement(desc, f"{{{DIGIKAM_NS}}}TagsList")
    dk_seq = etree.SubElement(dk, f"{{{RDF_NS}}}Seq")
    for tag in tags:
        li = etree.SubElement(dk_seq, f"{{{RDF_NS}}}li")
        li.text = tag


def _set_dc_description(desc: etree._Element, text: str) -> None:
    _remove_child(desc, f"{{{DC_NS}}}description")
    if text == "":
        return
    dc_desc = etree.SubElement(desc, f"{{{DC_NS}}}description")
    alt = etree.SubElement(dc_desc, f"{{{RDF_NS}}}Alt")
    li = etree.SubElement(alt, f"{{{RDF_NS}}}li", attrib={f"{{{XML_NS}}}lang": "x-default"})
    li.text = text
