# ==============================================================================
# justfile — the project's operational vocabulary (Practices Playbook Pillars
# I and V)
#
# This file is the single source of truth for how anyone — human or agent —
# runs this project. Every runbook, every Claude Code skill under
# .claude/commands/, and every CI job delegates to these verbs instead of
# reimplementing the steps behind them. "How do we do X?" is answered with a
# verb name, not a paragraph.
#
# Structure:
#   1. Universal Core Verbs — required for every project (webapps, libraries,
#      and native apps). Fill each recipe body for your stack.
#   2. Optional Service / App Runtime Verbs — delete the ones that do not apply
#      to your archetype (e.g., libraries without background services or DBs).
#
# Keep the verb NAMES stable — anything that calls `just <verb>` (a skill,
# a workflow file, a teammate's habit) breaks the moment a name changes.
#
# NOTE: `just --list` shows the LAST comment line above each recipe as its
# doc string — keep that line a one-line summary; contract details go above.
# ==============================================================================

set shell := ["bash", "-euo", "pipefail", "-c"]
set windows-shell := ["bash.exe", "-euo", "pipefail", "-c"]

# List every recipe with its doc comment (run with no args).
default:
    @just --list

# ==============================================================================
# 1. UNIVERSAL CORE VERBS (Webapps/Services, Libraries/Packages, Native Apps)
# ==============================================================================

# CONTRACT: idempotent bootstrap. Safe to re-run on a machine that already has
# a working environment.
# Archetype shapes:
#   - Webapp/Service: write .env from .env.example if missing → start services
#     → apply schema → seed realistic data → print URLs and credentials.
#   - Library/Package: install pinned toolchain & locked dependencies (e.g.
#     `uv sync`, `npm ci`, `cargo fetch`) → install hooks → run smoke check.
#   - Native App: verify/install SDK & locked dependencies → prepare local
#     config/assets → launch app in dev/simulator mode (or print run steps).
#
# Bootstrap a ready-to-use dev environment (idempotent).
dev:
    @echo "not implemented — FILL: idempotent bootstrap for your archetype" >&2; exit 1

# CONTRACT: build the distributable artifact(s) cleanly from source + lockfile
# (e.g. production container image, wheel/sdist/npm tarball/crate, or native
# binary / app bundle).
#
# Build the distributable artifact(s) from source and lockfile.
build:
    @echo "not implemented — FILL: build container image, package dist, or native binary" >&2; exit 1

# CONTRACT: run the automated test suite. Supports `just test` (all tiers) or
# `just test <tier>` for `unit`, `integration`, or `e2e`. Deterministic: no
# flaky retries, no skipped test without a reason string (Pillar IV).
#
# Run the automated test suite (all tiers, or pass: unit | integration | e2e).
test tier="all":
    #!/usr/bin/env bash
    set -euo pipefail
    case "{{tier}}" in
        all)
            echo "not implemented — FILL: run unit + integration + e2e tiers" >&2
            exit 1
            ;;
        unit)
            echo "not implemented — FILL: run tests/unit/" >&2
            exit 1
            ;;
        integration)
            echo "not implemented — FILL: run tests/integration/ against real boundary" >&2
            exit 1
            ;;
        e2e)
            echo "not implemented — FILL: run tests/e2e/" >&2
            exit 1
            ;;
        *)
            echo "Unknown test tier '{{tier}}'. Expected: all | unit | integration | e2e" >&2
            exit 1
            ;;
    esac

# CONTRACT: static analysis only. Reports problems; never mutates files. A
# non-zero exit means real findings, not a formatting nit `fmt` would fix.
#
# Static analysis, check-only — never mutates files.
lint:
    @echo "not implemented — FILL: run the linter in check-only mode" >&2; exit 1

# CONTRACT: auto-format the codebase in place. Idempotent — running it twice
# in a row produces no further diff. Pairs with the pre-commit hook so local
# and CI never disagree about what "formatted" means.
#
# Auto-format the codebase in place (idempotent).
fmt:
    @echo "not implemented — FILL: run the formatter, writing changes" >&2; exit 1

# CONTRACT: static type checking only. Read-only, like `lint` — reports, does
# not fix.
#
# Static type checking, check-only.
typecheck:
    @echo "not implemented — FILL: run the type checker in check-only mode" >&2; exit 1

# CONTRACT: verify committed generated artifacts, schemas, or contracts match
# their source definitions.
# Archetype shapes:
#   - Webapp/Service: ORM models match committed DB migrations.
#   - Library/Package: public API / OpenAPI / protobuf / type bindings / lockfile
#     match source definitions.
#   - Native App: local persistence schema / generated bindings / assets match.
#
# Verify committed schemas/contracts match their source definitions.
check-drift:
    @echo "not implemented — FILL: check schema, API contract, or codegen drift" >&2; exit 1

# CONTRACT: destructive. Tears down local state (containers/volumes for webapps;
# virtualenvs/caches/build outputs for libraries & native apps) and rebuilds it
# from scratch via `dev`. Must ask for a typed confirmation before doing
# anything irreversible (Pillar VIII: friction is a design tool).
#
# DESTRUCTIVE: tear down local state and rebuild from scratch (asks for confirmation).
reset:
    #!/usr/bin/env bash
    set -euo pipefail
    echo "This will permanently destroy local services, volumes, build caches, and local data." >&2
    read -r -p "Type 'yes' to continue: " confirmation
    if [ "$confirmation" != "yes" ]; then
        echo "Aborted — no changes made." >&2
        exit 1
    fi
    echo "not implemented — FILL: clean local state/volumes/build dirs, then invoke \`just dev\`" >&2
    exit 1

# CONTRACT: print SemVer computed from git history or manifest single-source
# (never duplicated or hand-edited in multiple places).
# Two supported modes (Playbook Pillar VII):
#   - Mode 1 (History-computed): GitVersion / hatch-vcs / setuptools-scm for
#     services and git-checkout builds.
#   - Mode 2 (Manifest single-source): read from pyproject.toml / Cargo.toml /
#     CMakeLists.txt / VERSION for libraries built downstream from .git-less
#     source tarballs (conda-forge, vcpkg, crates.io, PyPI sdist), gated by
#     tag-equality in CI.
# Usage:
#   - `just version` (default `current`): current version (e.g. 0.2.0-alpha.4 or manifest version).
#   - `just version released`: latest released SemVer tag on `main` (or 0.0.0
#     before the first tag), used by /release and /hotfix as the bump base.
#
# Print SemVer (`current` or `released`).
version mode="current":
    #!/usr/bin/env bash
    set -euo pipefail
    case "{{mode}}" in
        released|--released)
            tag="$(git describe --tags --abbrev=0 --match "v[0-9]*" origin/main 2>/dev/null || true)"
            if [ -n "$tag" ]; then
                echo "${tag#v}"
            else
                echo "0.0.0"
            fi
            ;;
        current)
            echo "not implemented — FILL: Mode 1 (gitversion / hatch-vcs) or Mode 2 (read manifest version)" >&2
            exit 1
            ;;
        *)
            echo "Unknown mode '{{mode}}'. Expected: current | released" >&2
            exit 1
            ;;
    esac

# CONTRACT: read-only environment health check (Pillar V: dual-runnable by
# humans and `/doctor`). Runs every check without stopping on failure, prints a
# Markdown status table, and exits non-zero if any check reports FAIL.
#
# Read-only environment health check (pass/fail punch list).
doctor:
    #!/usr/bin/env bash
    set -uo pipefail
    failures=0
    rows=()

    add_row() {
        rows+=("| $1 | $2 | $3 | $4 |")
        if [ "$3" = "FAIL" ]; then
            failures=$((failures + 1))
        fi
    }

    # 1. Git repo + status
    if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
        dirty="$(git status --porcelain)"
        if [ -z "$dirty" ]; then
            add_row 1 "Git repo + status" "OK" "clean"
        else
            count="$(printf '%s\n' "$dirty" | wc -l | tr -d ' ')"
            add_row 1 "Git repo + status" "OK" "dirty (${count} path(s))"
        fi
    else
        add_row 1 "Git repo + status" "FAIL" "not inside a git work tree"
    fi

    # 2. Task runner present
    if command -v just >/dev/null 2>&1; then
        add_row 2 "Task runner present" "OK" "$(just --version)"
    else
        add_row 2 "Task runner present" "FAIL" "just not found on PATH"
    fi

    # 3. Commit hooks installed
    if [ -f .git/hooks/pre-commit ]; then
        add_row 3 "Commit hooks installed" "OK" ".git/hooks/pre-commit present"
    else
        add_row 3 "Commit hooks installed" "FAIL" ".git/hooks/pre-commit missing (run pre-commit install)"
    fi

    # 4. Agent context sync (CLAUDE.md vs sibling files)
    if [ -f CLAUDE.md ]; then
        drifted=()
        checked=()
        for sibling in GEMINI.md AGENTS.md .cursorrules; do
            if [ -f "$sibling" ]; then
                checked+=("$sibling")
                if ! cmp -s CLAUDE.md "$sibling"; then
                    drifted+=("$sibling")
                fi
            fi
        done
        if [ ${#drifted[@]} -gt 0 ]; then
            add_row 4 "Agent context sync" "FAIL" "drifted from CLAUDE.md: ${drifted[*]}"
        elif [ ${#checked[@]} -gt 0 ]; then
            add_row 4 "Agent context sync" "OK" "in sync: ${checked[*]}"
        else
            add_row 4 "Agent context sync" "OK" "CLAUDE.md only (no sibling files)"
        fi
    else
        add_row 4 "Agent context sync" "SKIP" "CLAUDE.md not present"
    fi

    # 5. Env contract (.env vs .env.example — key names only, never values)
    if [ -f .env.example ]; then
        expected_keys="$(awk -F= '/^[A-Za-z_][A-Za-z0-9_]*=/ {print $1}' .env.example | sort -u)"
        if [ -z "$expected_keys" ]; then
            add_row 5 "Env contract (.env)" "SKIP" "no env keys defined in .env.example"
        elif [ ! -f .env ]; then
            add_row 5 "Env contract (.env)" "FAIL" ".env missing (.env.example defines keys)"
        else
            actual_keys="$(awk -F= '/^[A-Za-z_][A-Za-z0-9_]*=/ {print $1}' .env | sort -u)"
            missing="$(comm -23 <(printf '%s\n' "$expected_keys") <(printf '%s\n' "$actual_keys") | paste -sd, -)"
            extra="$(comm -13 <(printf '%s\n' "$expected_keys") <(printf '%s\n' "$actual_keys") | paste -sd, -)"
            if [ -z "$missing" ] && [ -z "$extra" ]; then
                add_row 5 "Env contract (.env)" "OK" "keys match .env.example"
            else
                detail=""
                [ -n "$missing" ] && detail="missing: ${missing}"
                [ -n "$extra" ] && detail="${detail:+${detail}; }extra: ${extra}"
                add_row 5 "Env contract (.env)" "FAIL" "$detail"
            fi
        fi
    else
        add_row 5 "Env contract (.env)" "SKIP" ".env.example not present"
    fi

    # 6. Toolchain / container runtime (FILL for your archetype)
    # Example (containerized webapp):
    #   if docker info >/dev/null 2>&1; then add_row 6 "Runtime" "OK" "docker ready"; else add_row 6 "Runtime" "FAIL" "docker daemon not running"; fi
    # Example (Python library):
    #   if command -v uv >/dev/null 2>&1; then add_row 6 "Runtime" "OK" "$(uv --version)"; else add_row 6 "Runtime" "FAIL" "uv missing"; fi
    add_row 6 "Toolchain / runtime" "SKIP" "FILL: add runtime/SDK liveness check in justfile"

    # 7. Runtime health check (delegates to `just health` if defined & implemented)
    if just --summary 2>/dev/null | tr ' ' '\n' | grep -qx "health"; then
        if just --show health 2>/dev/null | grep -q "not implemented"; then
            add_row 7 "Runtime health" "SKIP" "just health not implemented yet"
        elif just health >/dev/null 2>&1; then
            add_row 7 "Runtime health" "OK" "just health passed"
        else
            add_row 7 "Runtime health" "FAIL" "just health exited non-zero"
        fi
    else
        add_row 7 "Runtime health" "SKIP" "no health recipe (non-service project)"
    fi

    # 8. Git LFS fixtures hydrated (when .gitattributes tracks LFS files)
    if [ -f .gitattributes ] && grep -q "filter=lfs" .gitattributes; then
        if ! command -v git-lfs >/dev/null 2>&1; then
            add_row 8 "Git LFS fixtures" "FAIL" "git-lfs not installed (.gitattributes uses filter=lfs)"
        else
            unhydrated=0
            while IFS= read -r lfs_file; do
                [ -f "$lfs_file" ] || continue
                if head -n 1 "$lfs_file" 2>/dev/null | grep -q "^version https://git-lfs.github.com/spec/v1"; then
                    unhydrated=$((unhydrated + 1))
                fi
            done < <(git lfs ls-files -n 2>/dev/null || true)
            if [ "$unhydrated" -gt 0 ]; then
                add_row 8 "Git LFS fixtures" "FAIL" "${unhydrated} unhydrated LFS pointer(s) — run 'git lfs pull'"
            else
                add_row 8 "Git LFS fixtures" "OK" "all tracked LFS fixtures hydrated"
            fi
        fi
    else
        add_row 8 "Git LFS fixtures" "SKIP" "no LFS-tracked files"
    fi

    echo "| # | Check | Status | Detail |"
    echo "| --- | --- | --- | --- |"
    printf '%s\n' "${rows[@]}"
    echo
    if [ "$failures" -eq 0 ]; then
        echo "All green."
        exit 0
    else
        echo "${failures} issue(s) — see above."
        exit 1
    fi

# CONTRACT: read-only outdated dependency report across project ecosystems.
#
# Report outdated dependencies (read-only).
deps-check:
    @echo "not implemented — FILL: run outdated-dependency check (e.g. uv tree --outdated, npm outdated, cargo outdated)" >&2; exit 1

# CONTRACT: upgrade lockfile, rebuild (`just build`, rolling back lockfile on
# build failure), and run `just test` (leaving lockfile diff in place on test
# failure for inspection). Never commits. Requires a clean working tree.
#
# Upgrade lockfile, rebuild, and test — never commits.
deps-update:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -n "$(git status --porcelain)" ]; then
        echo "Uncommitted changes — commit or stash before running deps-update." >&2
        exit 1
    fi
    echo "not implemented — FILL: upgrade lockfile, run 'just build' (git checkout lockfile on failure), then 'just test'" >&2
    exit 1

# ==============================================================================
# 2. OPTIONAL SERVICE / APP RUNTIME VERBS
#    Delete any recipes below that do not apply to your archetype (e.g., pure
#    libraries with no background services, migrations, or HTTP endpoints).
# ==============================================================================

# CONTRACT: start already-configured background services without touching
# schema or seed data. The lighter sibling of `dev`.
#
# Start configured background services (no schema/seed steps).
up:
    @echo "not implemented — FILL: start background services (or delete if not a service)" >&2; exit 1

# CONTRACT: stop services started by `up`/`dev` without destroying data volumes.
#
# Stop background services, preserving data volumes.
down:
    @echo "not implemented — FILL: stop services, preserve volumes (or delete if not a service)" >&2; exit 1

# CONTRACT: apply any pending datastore schema migrations. Must be safe and a
# no-op when the datastore is already up to date.
#
# Apply pending schema migrations (no-op when up to date).
migrate:
    @echo "not implemented — FILL: apply pending migrations (or delete if no datastore)" >&2; exit 1

# CONTRACT: check running app or packaged library/CLI health.
#   - Webapp / Service: curl `/health` endpoint and pretty-print status/version.
#   - Library / Native CLI (if kept): import package or run binary to print
#     version, runtime config, and hardware/backend capabilities (e.g. CUDA/SIMD).
# Read-only; exits non-zero if unreachable, unimportable, or unhealthy.
#
# Check runtime or artifact health and print status.
health:
    @echo "not implemented — FILL: curl /health or print package version & backend capabilities" >&2; exit 1

# CONTRACT: convenience alias for `just test e2e` — run the end-to-end tier
# against a running stack, clean consumer install, or native app/simulator.
#
# Run the end-to-end suite.
e2e:
    @just test e2e
