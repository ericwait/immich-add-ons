> Status: adopted | Audience: contributors and agents | See also:
> [Philosophy.md](Philosophy.md), [../decisions/README.md](../decisions/README.md)

# Architecture

## System shape

`immich-add-ons` is a modular suite in one repository and one container: a
shared Python core (`src/immich_addons/`) powers the FastAPI web backend, Typer
CLI, and background workers, and serves the built React/TypeScript SPA (`web/`).
(decision 2026-11-29, v0.1.0)

## Boundary & sync model

- **Immich REST API first:** All Immich reads and writes go through Immich's
  HTTP REST API (verified against Immich `v3.4.2`). Direct writes to Immich's
  Postgres database are explicitly out of scope. (decision 2026-11-29, v0.1.0)
- **Local SQLite state:** `data/immich-addons.db` stores only add-on-specific
  state (`sync_log` audit entries and future `video_face_appearances`).
- **Authentication:** The Web UI authenticates via Immich `POST /api/auth/login`
  and stores the caller's Immich access token in an `HttpOnly` cookie so all
  API operations respect per-user Immich permissions. Background workers use an
  optional `IMMICH_API_KEY`. (decision 2026-11-29, v0.1.0)

## Mandatory XMP sidecar strategy

Inspected Immich `v3.4.2` (`metadata.service.js`) establishes that Immich's
`getSidecarCandidates` checks `[existing sidecarFile.path, "<originalPath>.xmp", "<basename>.xmp"]`,
while Adobe Lightroom reads `<basename>.xmp`. Immich also treats `rating: null`
as unrated (`ConvertRating0ToNull`), whereas XMP uses `xmp:Rating="0"`.
(decision 2026-11-29, v0.1.0)

Accordingly, every rating/tag/pick mutation:
1. Updates Immich via `PUT /api/assets/{id}` or `/api/tags/*`.
2. Maps `asset.originalPath` through `IMMICH_PATH_MAP` (rejecting path traversal).
3. Atomically writes `<basename>.xmp` (`lxml` preserving existing `crs:*`/EXIF
   namespaces), and also updates `<originalPath>.xmp` if that file already
   exists on disk.
4. Fails loudly (HTTP `422` + `sync_log` failure entry) when `XMP_REQUIRE_SIDECAR=true`
   and the path cannot be mapped or written.

## Video faces architecture (v0.2.0 target)

Inspected Immich `v3.4.2` (`person.service.js`) confirms `POST /api/faces`
accepts `VIDEO` assets directly. v0.2.0 will sample frames with FFmpeg, call
Immich's existing `immich-machine-learning` service for face detection and
embeddings, link people via `POST /api/faces` (with Tag fallback), and store
per-frame timestamps in `video_face_appearances`. (decision 2026-11-29, v0.1.0)

## Contract drift gate

`scripts/export_openapi.py` exports the FastAPI OpenAPI schema to
`contracts/openapi.json` and generates TypeScript types in
`web/src/api/generated.ts`. `just check-drift` fails if either file diverges.
