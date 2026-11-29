# immich-add-ons

A modular, BSD-3-Clause open-source companion suite for **Immich** — starting with rapid keyboard-driven star/tag triage + mandatory Lightroom-compatible XMP sidecar sync, and expanding into video face recognition and synced asset workflows.

## Why `immich-add-ons`?

- **Keep Immich and Lightroom in sync:** Every star rating, tag, pick, or metadata update writes to Immich via its REST API **and** atomically writes an `.xmp` sidecar on disk (`<basename>.xmp` for Lightroom + Immich compatibility, plus `<originalPath>.xmp` if already present).
- **Rapid Keyboard-First Culling:** Review Immich queues (unrated assets, albums, external folders, date ranges, or smart search) in a fast Loupe + Filmstrip view or 2–4x Side-by-Side Compare view with synchronized zoom and pan.
- **Modular Suite Architecture:** One container and CLI (`immich-addons`) built on a shared Python core (`FastAPI` + `Typer` + `SQLite` + `lxml`) and a snappy `React` + `TypeScript` UI.

## Features (v0.1.0)

- **Immich Token-Passthrough Auth:** Sign in with your Immich account (`HttpOnly` cookie session) so Immich library and asset permissions are respected.
- **Queue Builders:** Load Unrated assets, Albums, External Library Folders, Date Ranges, or Search queries, filtered by All / Photos / Videos.
- **Loupe + Filmstrip View:** Instant keyboard triage (`1`–`5` stars with optional auto-advance, `0` clear, `P` favorite/pick, `A` archive, `X` trash, `T` quick tags).
- **2–4x Side-by-Side Compare:** Synchronized scroll-wheel zoom (`1x`–`8x`) and click-drag panning across burst shots, with per-slot rating and culling controls.
- **Mandatory XMP Sidecar Engine:** Pure-Python `lxml` XMP writer (no `exiftool` binary required) that preserves existing Adobe Camera Raw (`crs:*`) edits while syncing `xmp:Rating`, `dc:subject`, `lr:hierarchicalSubject`, `digiKam:TagsList`, and `xmp:Label`.
- **SQLite Sync Audit Log:** Every Immich + XMP mutation is logged locally (`GET /api/sync/log`) and viewable inside the UI.

## Quick Start (Docker Sidecar)

1. Copy `.env.example` to `.env` and set `IMMICH_URL` and `IMMICH_PATH_MAP`:
   ```env
   IMMICH_URL=http://immich_server:2283
   IMMICH_PATH_MAP=/external=/external,/data/library=/data/library,/external_video=/external_video
   XMP_REQUIRE_SIDECAR=true
   ```
2. Adapt [docker-compose.example.yml](docker-compose.example.yml) so `immich-add-ons` shares your Immich Docker network and mounts the same photo/video volumes.
3. Start the container:
   ```bash
   docker compose up -d
   ```
4. Open `http://localhost:8080` and sign in with your Immich account.

## Local Development

Prerequisites: Python 3.12+, [`uv`](https://docs.astral.sh/uv/), Node.js 22+, `npm`, and [`just`](https://github.com/casey/just).

```bash
cp .env.example .env
just dev
just doctor
```

Run checks and tests:

```bash
just lint
just typecheck
just check-drift
just test
```

See [docs/development/Getting-Started.md](docs/development/Getting-Started.md) for the full developer guide.

## Keyboard Shortcuts

| Key | Action |
| --- | --- |
| `1` – `5` | Set 1–5 star rating (auto-advances when enabled) |
| `0` | Clear star rating |
| `←` / `→` or `H` / `L` | Previous / next asset |
| `P` | Toggle Pick / Favorite |
| `A` | Toggle Archive |
| `X` | Move to Immich Trash |
| `T` | Focus quick tag input |
| `C` | Pin / unpin active asset for Compare |
| `V` | Toggle Loupe / Compare view |
| `R` | Reset zoom & pan in Compare view |
| `?` | Open shortcut help |

## Roadmap

- **v0.1.0 (Current):** Core foundation, Rapid Scoring & Tagging UI, 2–4x Synced Compare, Mandatory XMP Sidecar Sync.
- **v0.2.0:** Video Face Detection & Recognition — sample video frames via FFmpeg, call Immich's existing ML service (`immich-machine-learning`), link matched people natively via Immich `POST /api/faces`, and store face timestamps in SQLite.
- **v0.3.0:** Bidirectional XMP reconciliation (NAS/Lightroom edits ↔ Immich), stacking & derivative workflows, and safe cross-system cull/delete/archive.

## License

Licensed under the [BSD-3-Clause License](LICENSE).
