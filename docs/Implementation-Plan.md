> Status: v0.1.0 shipped; v0.2.0 next | Audience: contributors and agents |
> See also: [docs/README.md](README.md), [../CHANGELOG.md](../CHANGELOG.md)

# Implementation plan

## Backlog

- **v0.2.0 — Video Face Detection & Recognition:** FFmpeg frame sampler,
  `immich-machine-learning` RPC client, People embedding matching, native
  `POST /api/faces` linking with Tag fallback, and timeline face scrubbing UI.
- **v0.3.0 — Extended Synced Asset Operations:** Bidirectional XMP
  reconciliation (Lightroom/NAS edits ↔ Immich for ratings, tags, descriptions,
  dates, GPS), stacking & derivative workflows, and safe cross-system
  cull/delete/archive.

## Progress log

- **2026-11-29** — Phase 0 engineering substrate and v0.1.0 rapid scoring,
  tagging, 2–4x synced compare, and mandatory XMP sidecar sync shipped on
  `develop` / `main` (`v0.1.0`).
