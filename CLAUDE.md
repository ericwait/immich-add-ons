# CLAUDE.md — Project Context

## What This Repository Is

`immich-add-ons` — a modular, BSD-3-Clause open-source companion suite (FastAPI + Typer CLI + SQLite + React/TypeScript SPA in one container) that extends an Immich server with rapid star/tag triage, mandatory Lightroom-compatible XMP sidecar sync, and upcoming video face recognition.

**Status:** v0.1.0 ready for release on `main` / `develop`.

## Goal & Guiding Principle

Keep Immich as the live media catalog and on-disk `.xmp` sidecars as the portable source of truth—every metadata or rating change updates Immich via its REST API and writes disk `.xmp` sidecars cleanly so Immich and desktop tools like Lightroom stay in sync. See [docs/design/Philosophy.md](docs/design/Philosophy.md).

## Repository Map

```text
src/immich_addons/      Python backend core, Immich client, XMP engine, API, and CLI
web/                    React + TypeScript + Vite rapid triage & compare UI
scripts/                Contract codegen (`export_openapi.py`)
contracts/              Committed OpenAPI schema (`openapi.json`)
tests/                  Test tiers (`unit/`, `integration/`, `e2e/`)
docs/design/            Architecture, philosophy, stakeholder contracts, inline decisions
docs/development/       Setup and testing runbooks
ops/                    Platform bootstrap (`bootstrap-repo.sh`)
justfile                Canonical commands — entry point for every operation
uv.lock                 Locked Python dependencies
web/package-lock.json   Locked frontend dependencies
```

## Commands

| Task | Command |
| --- | --- |
| Bootstrap / run locally | `just dev` |
| Build distributable artifact | `just build` |
| Run tests (all / one tier) | `just test` / `just test <unit\|integration\|e2e\|web>` |
| Lint / auto-format | `just lint` / `just fmt` |
| Type check | `just typecheck` |
| Check contract / schema drift | `just check-drift` |
| Environment health check | `just doctor` |
| Apply SQLite migrations | `just migrate` |
| Reset local environment | `just reset` — destructive; asks for confirmation |

## Key Design Decisions — and Non-Goals

- **Modular suite in one repo/container:** Shared Python core powers FastAPI, Typer CLI, and background workers, serving the built React SPA. See [docs/design/Architecture.md](docs/design/Architecture.md).
- **Immich REST API first + SQLite + NAS mounts:** All Immich mutations go through Immich's REST API; SQLite holds only add-on audit/state tables; `IMMICH_PATH_MAP` resolves asset paths for `.xmp` writes.
- **Mandatory XMP sidecar sync:** Every star/tag/pick mutation writes `<basename>.xmp` (Lightroom standard, natively read by Immich) and updates `<originalPath>.xmp` if already present on disk.
- **Per-user Immich login passthrough:** UI authenticates via `/api/auth/login` with an `HttpOnly` cookie holding the user's Immich token so per-user Immich permissions apply.
- **Non-goals:** Direct writes to Immich's internal Postgres database; mutating original RAW or video binary files during triage.

## Current State / Active Work

- **v0.1.0:** Core Immich v3.4.2 client, path mapper, pure-Python `lxml` XMP engine, SQLite sync audit log, FastAPI triage API, Typer CLI, and React Loupe/Filmstrip/2–4x Synced Compare UI. See [docs/Implementation-Plan.md](docs/Implementation-Plan.md).

## Conventions

- **Branching:** `develop` is the integration branch; `feature/*`, `fix/*`, and `docs/*` PR into `develop`. `hotfix/*` branches off `main`, PRs to `main`, and back-merges `main` into `develop` via PR. Merge commits only (never squash).
- **All changes land via PRs;** CI runs fast-tier checks on every PR and the full gate (`changelog-gate`, `e2e-tests`, `vuln-scan`) on PRs into `main`.
- **Testing:** Real SQLite DB and real filesystem `.xmp` writes in integration tests; mock only the remote Immich HTTP boundary (`respx`). Never mock the XMP or SQLite boundaries.
- **Guardian tests:** `tests/unit/test_xmp.py` and `tests/unit/test_path_map.py` guard sidecar fidelity and path traversal safety — change XMP/path logic → update their guardian tests in the same commit.
- **Format / lint / types:** `just fmt`, `just lint`, `just typecheck`; enforced by `.pre-commit-config.yaml` and CI.
- **Contract drift:** `scripts/export_openapi.py` generates `contracts/openapi.json` and `web/src/api/generated.ts`; verified by `just check-drift` in pre-commit and CI.
- **Changelog:** Keep a Changelog (`CHANGELOG.md`); PRs targeting `main` are gated by CI `changelog-gate`.
- **Secrets:** Never commit or print secrets. Machine-local config lives in `.env` matching `.env.example`; `gitleaks` blocks leaks in pre-commit and CI.
- **Agent-file sync:** Keep sibling agent files (`GEMINI.md`, `AGENTS.md`, `.cursorrules`), if created, identical to `CLAUDE.md` — enforced by pre-commit and CI `ops-validate`.
- **License:** BSD-3-Clause (`LICENSE`).

## Definition of Done

- [ ] Tests pass at every tier (`just test`)
- [ ] Lint, format, and types clean (`just lint`, `just typecheck`)
- [ ] Contract drift clean (`just check-drift`)
- [ ] Docs and `docs/decisions/README.md` updated if architecture/decisions changed
- [ ] `CHANGELOG.md` updated for user-facing changes

## Boundaries

Ask before, never assume: pushing or opening PRs, tagging or releasing, deploying, destructive data operations, and adding new dependencies. Never print secrets or env-file contents. On failure: stop, surface the raw error, and do not auto-recover past it.

## Gotchas — traps that have cost time

- **Windows `just` shell & shebangs:** `C:\Windows\System32\bash.exe` (WSL) shadows Git Bash, and `just` shebang recipes (`#!/usr/bin/env bash`) fail on Windows unless `cygpath.exe` is on `PATH`. `justfile` pins `windows-shell` to `C:\Program Files\Git\bin\bash.exe` and avoids `#!` shebangs (delegating multi-step scripts like `ops/doctor.sh` instead).
- **Immich v3.4.2 unrated assets use `null`, not `0`:** Clearing a rating via `PUT /api/assets/{id}` requires `"rating": null`, whereas XMP sidecars store unrated as `xmp:Rating=0`.
- **Immich vs Lightroom `.xmp` filenames:** Immich's `getSidecarCandidates` checks `[existing sidecar, "<originalPath>.xmp", "<basename>.xmp"]`, whereas Lightroom only reads `<basename>.xmp`. Always default new sidecars to `<basename>.xmp` and update `<originalPath>.xmp` if it already exists.
- **Immich v3.4.2 `POST /api/faces` accepts videos:** Verified in `person.service.js` — `createFace` does not reject `VIDEO` assets, enabling native Immich People linking in v0.2.0.
