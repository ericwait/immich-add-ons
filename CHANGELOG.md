# Changelog

All notable changes to this project are documented in this file.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and Semantic Versioning.

## [Unreleased]

### Added

### Changed

### Fixed

### Deprecated

### Removed

### Known Issues

## [0.1.0] - 2026-11-29

### Added

- Modular Python (`FastAPI` + `Typer` + `SQLite` + `lxml`) and React/TypeScript (`Vite`) application scaffold with multi-stage `Dockerfile` and `docker-compose.example.yml`.
- Per-user Immich v3.4.2 authentication passthrough (`HttpOnly` session cookie) and async `ImmichClient`.
- Configurable `IMMICH_PATH_MAP` resolver with traversal protection and mandatory atomic `.xmp` sidecar writer preserving existing Adobe Camera Raw namespaces while remaining compatible with both Lightroom (`<basename>.xmp`) and Immich (`<originalPath>.xmp` dual-sync when present).
- Queue builders for Unrated assets, Albums, External Folders, Date Ranges, and Search queries.
- Keyboard-driven Loupe + Filmstrip triage UI, quick tag palette, 2–4x Side-by-Side Compare view with synchronized zoom/pan, and SQLite Sync Audit Log drawer.
- OpenAPI-to-TypeScript contract drift gate (`just check-drift`), full `unit` / `integration` / `e2e` / `web` test suites, and CI/Release workflows.

### Known Issues

- Video face recognition is scheduled for `v0.2.0` (`video_face_appearances` schema placeholder is included).
- Bidirectional NAS-to-Immich XMP reconciliation and asset stacking derivatives are scheduled for `v0.3.0`.
