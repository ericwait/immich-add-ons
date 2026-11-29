> Status: adopted | Audience: anyone designing triage or sync workflows |
> See also: [../Philosophy.md](../Philosophy.md)

# Photographer

The primary user managing a large photo and video library across Immich and
desktop editing tools (such as Adobe Lightroom) backed by NAS/external storage.

## Domain of awareness

- Which queue or shoot they are culling (unrated assets, album, external folder,
  date range, or search query).
- Whether XMP sidecar sync is healthy and mapped to their NAS/local mounts.

## Data this role keeps current

- Star ratings (`1–5` or cleared), pick/archive/trash decisions, and tags.
- `IMMICH_PATH_MAP` mount configuration when deploying on a new host.

## Value this role receives

- Sub-second keyboard culling (`1–5`, auto-advance, `P`/`A`/`X`/`T`) and
  synchronized 2–4x zoom comparison without waiting on heavy desktop catalogs.
- Guaranteed `.xmp` sidecar persistence alongside Immich API updates so edits
  appear automatically in Lightroom and survive Immich rescans.

## Not expected to

- Manually re-apply ratings or tags in both Immich and Lightroom.
- Run raw SQL against Immich's Postgres database.
