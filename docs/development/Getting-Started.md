> Status: [FILL: draft / adopted] | Audience: new contributors and agents
> bootstrapping a checkout | See also: [Testing.md](Testing.md),
> [../README.md](../README.md)

# Getting started

## Prerequisites

Install on the host:

- **Task runner:** `just` (and `pre-commit` for local commit hooks).
- **Archetype runtime (pick what matches this project):**
  - *Webapp / service:* [FILL: e.g. `docker` / container runtime; services and
    tooling live in containers].
  - *Library / package:* [FILL: e.g. `uv` / `mise` / `rustup` — pinned
    project-local toolchain].
  - *Native / desktop / mobile app:* [FILL: e.g. Xcode / Android SDK / Rust +
    system libraries — pinned SDK/toolchain].

## Quick start

```bash
git clone [FILL: repo URL]
cd [FILL: repo directory]

# If this project uses local runtime secrets (.env.example defines keys):
cp .env.example .env
# Generate local secrets — never share these values, never commit .env:
openssl rand -hex 16

just dev
just doctor
```

`just doctor` runs the read-only environment punch list and should end with
`All green.` (or `SKIP` only for optional items). If a check fails, see
Troubleshooting below before doing anything else.

## What `just dev` does

Idempotent — safe to re-run at any time, including on an already-working
checkout:

- **Webapp / service:** materializes/validates `.env`, starts containerized
  services (app + datastore + [FILL: cache, proxy, mail-catcher, …]), runs
  `just migrate`, seeds realistic dev data if empty, and prints URLs and local
  credentials.
- **Library / package:** installs the pinned runtime and locked dependencies
  into a project-local environment, ensures pre-commit hooks are installed, and
  runs a quick smoke test.
- **Native app:** verifies the pinned SDK and locked dependencies, prepares
  local config/assets, and launches or prints instructions for running in
  dev/simulator mode.

## Install the commit hooks

One-time, per clone:

```bash
pre-commit install
```

Without this, `just lint` and CI still catch everything — but you'll find out
at push time instead of commit time.

## Resetting

```bash
just reset
```

Destructive: tears down local state (containers and volumes, virtualenvs, or
build caches) and rebuilds from scratch via `just dev`. Asks for typed
confirmation before doing anything — the friction is deliberate, not a bug.
Use it whenever local state feels wrong; the environment is disposable by
design.

## Troubleshooting

[FILL: the traps that have actually cost someone time on this project —
port conflicts, stale volumes, toolchain cache corruption, simulator reset. Add
an entry the day something bites; a missing entry here means the next person
rediscovers it the hard way.]

## Where to go next

- Running and writing tests: [Testing.md](Testing.md).
- The full documentation map: [../README.md](../README.md).
- Agent-facing conventions and gotchas: `../../CLAUDE.md` at the repository
  root.
