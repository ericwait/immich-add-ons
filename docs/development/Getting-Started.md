> Status: adopted | Audience: contributors bootstrapping a checkout |
> See also: [Testing.md](Testing.md), [../README.md](../README.md)

# Getting started

## Prerequisites

- **Python 3.12+** and [`uv`](https://docs.astral.sh/uv/)
- **Node.js 22+** and `npm`
- **Task runner:** [`just`](https://github.com/casey/just)
- **Containers:** Docker (for `just build` and sidecar deployment)
- **Hooks:** `pre-commit` (installed automatically inside `.venv` via `uv sync`)

## Quick start

```bash
git clone https://github.com/ericwait/immich-add-ons.git
cd immich-add-ons

cp .env.example .env
# Edit .env to set IMMICH_URL and IMMICH_PATH_MAP for your NAS/library mounts

just dev
just doctor
```

`just doctor` runs a read-only environment check and exits zero when every
required check passes.

## What `just dev` does

Idempotent bootstrap:
1. Creates `.env` from `.env.example` if missing.
2. Installs locked Python dependencies via `uv sync --locked` (or `uv sync`).
3. Installs locked frontend dependencies via `npm --prefix web ci`.
4. Installs `pre-commit` hooks if `.git` is present.
5. Applies SQLite migrations (`just migrate`).

## Running locally in dev mode

Run the FastAPI backend and Vite dev server in two terminals:

```bash
uv run immich-addons serve --reload
npm --prefix web run dev
```

Or build the frontend and run the unified server:

```bash
npm --prefix web run build
uv run immich-addons serve
```

## Troubleshooting

- **Windows `bash.exe` / WSL error when running `just`:** `justfile` sets
  `windows-shell` to `C:\Program Files\Git\bin\bash.exe`. Ensure Git for
  Windows is installed at the standard location.
- **HTTP 422 on rating/tag edits:** Verify `IMMICH_PATH_MAP` in `.env` maps
  the Immich asset's `originalPath` prefix to a writable local/container path,
  or set `XMP_REQUIRE_SIDECAR=false` if running strictly remote without disk
  mounts.
