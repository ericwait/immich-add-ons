set shell := ["bash", "-euo", "pipefail", "-c"]
set windows-shell := ["C:\\Program Files\\Git\\bin\\bash.exe", "-euo", "pipefail", "-c"]

# List every recipe with its doc comment (run with no args).
default:
    @just --list

# Bootstrap a ready-to-use dev environment (idempotent).
dev:
    if [ ! -f .env ] && [ -f .env.example ]; then cp .env.example .env; echo "Created .env from .env.example"; fi
    uv sync
    npm --prefix web ci
    if [ -d .git ] && [ ! -f .git/hooks/pre-commit ] && uv run pre-commit --version >/dev/null 2>&1; then uv run pre-commit install; fi
    just migrate
    @echo "Dev environment ready. Run 'just doctor' to verify."

# Build the frontend bundle and production container image.
build:
    npm --prefix web run build
    ver="$(just version current)" && docker build --build-arg "VERSION=${ver}" -t "immich-add-ons:${ver}" -t "immich-add-ons:latest" .

# Run the automated test suite (all tiers, or pass: unit | integration | e2e | web).
test tier="all":
    case "{{tier}}" in \
        all) uv run pytest tests/unit tests/integration tests/e2e && npm --prefix web test ;; \
        unit) uv run pytest tests/unit ;; \
        integration) uv run pytest tests/integration ;; \
        e2e) npm --prefix web run build && uv run pytest tests/e2e ;; \
        web) npm --prefix web test ;; \
        *) echo "Unknown test tier '{{tier}}'. Expected: all | unit | integration | e2e | web" >&2; exit 1 ;; \
    esac

# Static analysis, check-only — never mutates files.
lint:
    uv run ruff check src tests scripts
    uv run ruff format --check src tests scripts
    npm --prefix web run lint

# Auto-format the codebase in place (idempotent).
fmt:
    uv run ruff check --fix src tests scripts
    uv run ruff format src tests scripts

# Static type checking, check-only.
typecheck:
    uv run mypy src
    npm --prefix web run typecheck

# Verify committed OpenAPI schema and generated TypeScript types match FastAPI.
check-drift:
    uv run python scripts/export_openapi.py --check

# Regenerate committed OpenAPI schema and TypeScript types.
gen-contracts:
    uv run python scripts/export_openapi.py

# DESTRUCTIVE: tear down local caches/build outputs and rebuild from scratch (asks for confirmation).
reset:
    echo "This will permanently destroy .venv, web/node_modules, web/dist, and local data/." >&2; \
    read -r -p "Type 'yes' to continue: " confirmation; \
    if [ "$confirmation" != "yes" ]; then echo "Aborted — no changes made." >&2; exit 1; fi; \
    rm -rf .venv web/node_modules web/dist data/ && just dev

# Print SemVer (`current` from pyproject.toml or `released` from git tags).
version mode="current":
    case "{{mode}}" in \
        released|--released) \
            tag="$(git describe --tags --abbrev=0 --match "v[0-9]*" origin/main 2>/dev/null || git describe --tags --abbrev=0 --match "v[0-9]*" main 2>/dev/null || true)"; \
            if [ -n "$tag" ]; then echo "${tag#v}"; else echo "0.0.0"; fi ;; \
        current) \
            python -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])' 2>/dev/null \
                || python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])' ;; \
        *) echo "Unknown mode '{{mode}}'. Expected: current | released" >&2; exit 1 ;; \
    esac

# Read-only environment health check (pass/fail punch list).
doctor:
    @bash ops/doctor.sh

# Report outdated dependencies (read-only).
deps-check:
    uv pip list --outdated || true
    npm --prefix web outdated || true

# Upgrade lockfiles, rebuild, and test — never commits.
deps-update:
    if [ -n "$(git status --porcelain)" ]; then echo "Uncommitted changes — commit or stash before running deps-update." >&2; exit 1; fi
    uv lock --upgrade
    npm --prefix web update
    if ! just build; then git checkout -- uv.lock web/package-lock.json; exit 1; fi
    just test

# Start the container stack using docker-compose.example.yml.
up:
    docker compose -f docker-compose.example.yml up -d

# Stop the container stack, preserving data volumes.
down:
    docker compose -f docker-compose.example.yml down

# Apply pending SQLite schema migrations (no-op when up to date).
migrate:
    uv run immich-addons migrate

# Check running app health and print status.
health:
    port="${APP_PORT:-8080}"; curl -fsS "http://127.0.0.1:${port}/api/health"; echo

# Run the end-to-end suite.
e2e:
    @just test e2e
