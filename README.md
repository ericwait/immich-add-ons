<!--
This is the KIT's own README — it explains the kit, not your project. Once
you've worked the Day-one checklist below, replace this file with your actual
project README. (Keep this file around in git history; you won't need it
again, but it costs nothing to keep.)
-->

# Project seed kit

A stack- and archetype-agnostic starting point for a new software project —
supporting **webapps/services**, **libraries/packages**, and **native/desktop/mobile
apps**. It implements the practices in
[`docs/Practices-Playbook.md`](docs/Practices-Playbook.md) as files, not just
advice, so a new repository begins with the scaffolding that usually gets bolted
on — badly, under pressure — six months in.

## How to use it

1. Create a new repository from this template (or copy this tree into an
   empty repository if your platform has no template feature).
2. Run `ops/bootstrap-repo.sh` to apply the platform settings this kit assumes
   (branch protection, required Tier-1 status checks, required reviewers, merge
   strategy) — see the script for what it changes and what it needs from you
   first.
3. Work the **Day one checklist** below. It is the fast path through
   `docs/Practices-Playbook.md`'s adoption order.
4. Replace this file with your project's real README. Nothing here describes
   your project — it describes the kit.

## The three-tier model

Every file in this kit falls into one of three tiers:

- **Tier 1 — ready.** Works verbatim, no stack decision required
  (`.gitignore`, `CHANGELOG.md` skeleton, `just doctor`, `just version released`,
  `.github/workflows/cache-cleanup.yml`, the `Secret scan`, `Validate ops
  artifacts` [with agent-file sync], and `Changelog gate` CI jobs, and the
  `github-actions` entry in `dependabot.yml`). Commit as-is.
- **Tier 2 — shapes.** Structurally complete but marked with
  `[FILL: description]` where a stack or archetype decision belongs — a
  task-runner verb, a CI step, a linter command. The shape encodes the practice;
  you supply the tool.
- **Tier 3 — platform settings.** Not a file at all: settings applied to the
  hosting platform (branch protection, required status checks, merge
  strategy) by `ops/bootstrap-repo.sh`. These can't live in the repository
  because they govern how the repository is written to.

**Deliberately absent:** a `LICENSE` file, seed data, guardian test suites,
philosophy content, and a gotchas list. Each of these must be *decided* or
*earned* by the project it belongs to — a starter kit that pre-fills them
would violate its own rule that policy should be a real decision, not an
inherited default.

## Archetype mapping

| Pillar / Practice | Webapp / Service | Library / Package / SDK | Native / Desktop / Mobile App |
| --- | --- | --- | --- |
| **Environment (`just dev`)** | `.env` + containers + `migrate` + seed | Pinned toolchain + editable/local build | Pinned SDK + assets + simulator/dev run |
| **Config (`.env.example`)** | Local secrets only (`APP_SECRET_KEY`, `DATABASE_URL`) | Zero required secrets; optional build/runtime toggles | Local signing/API keys or empty |
| **Primary boundary (Pillar IV)** | Real datastore at prod major version | Real public API, FS/OS, compiled extensions | Real persistence, IPC, target OS/simulator |
| **Drift gate (`just check-drift`)** | Models vs. committed DB migrations | Public API / codegen / bindings / lockfile sync | Local store schema / generated bindings |
| **Versioning (Pillar VII)** | History-computed (`GitVersion.yml`) | Manifest single-source + tag-equality gate (or `hatch-vcs`) | History-computed or manifest + tag gate |
| **Data stewardship (Pillar VIII)** | PII anonymizer + second-operator restore drill | Typed confirmation on snapshot regen; `lfs: false` fast CI | Typed confirmation on fixtures; LFS hydration |

## File inventory

| File | Tier | Pillar | Status |
| --- | --- | --- | --- |
| `README.md` | — | III | ready (replace after Day one) |
| `CLAUDE.md` | 2 | V | fill-in (ships as the agent-context template) |
| `CHANGELOG.md` | 1 | VII | ready |
| `CONTRIBUTING.md` | 1 | III, VI | ready |
| `justfile` | 1 & 2 | I, V | universal core + optional service verbs (`doctor` & `version released` ready) |
| `.env.example` | 2 | II | fill-in (or strip keys for pure libraries) |
| `.gitignore` | 1 | II | ready (uncomment archetype build dirs) |
| `.pre-commit-config.yaml` | 1 & 2 | II, V, VI | ready (`gitleaks` + `agent-file-sync`); fill-in (linter/formatter/drift) |
| `GitVersion.yml` | 2 | VII | fill-in (optional) |
| `docs/README.md` | 1 | III | ready |
| `docs/Practices-Playbook.md` | 1 | III | ready |
| `docs/Implementation-Plan.md` | 2 | III | fill-in |
| `docs/design/Philosophy.md` | 2 | III | fill-in |
| `docs/design/Stakeholders/_TEMPLATE.md` | 2 | III | fill-in |
| `docs/decisions/README.md` | 1 | III | ready |
| `docs/archive/README.md` | 1 | III | ready |
| `docs/development/Getting-Started.md` | 2 | I, III | fill-in |
| `docs/development/Testing.md` | 2 | III, IV | fill-in |
| `.github/PULL_REQUEST_TEMPLATE.md` | 1 | VI | ready |
| `.github/CODEOWNERS` | 2 | VI | fill-in (commented stub) |
| `.github/dependabot.yml` | 1 | VII | ready (`github-actions`); fill-in (package ecosystem) |
| `.github/workflows/ci.yml` | 1 & 2 | II, VI, VII | Tier-1 (`secret-scan`, `ops-validate`, `changelog-gate`) ready; Tier-2 fill-in |
| `.github/workflows/release.yml` | 2 | VII | fill-in (archetype examples: container, package, native) |
| `.github/workflows/cache-cleanup.yml` | 1 | VI | ready |
| `.claude/commands/doctor.md` | 1 | V | ready (delegates to `just doctor`) |
| `.claude/commands/dev-reset.md` | 2 | I, V | ready (delegates to `just reset` / `just dev`) |
| `.claude/commands/release.md` | 2 | V, VII | ready (uses `just version released`) |
| `.claude/commands/hotfix.md` | 2 | V, VII | ready (PR-based back-merge to `develop`) |
| `.claude/commands/deps-check.md` | 2 | V, VII | fill-in (`just deps-check`) |
| `.claude/commands/deps-update.md` | 2 | V, VII | fill-in (`just deps-update`) |
| `tests/README.md` | 1 | IV | ready |
| `tests/unit/`, `tests/integration/`, `tests/e2e/` | 2 | IV | fill-in (empty until first test) |
| `ops/bootstrap-repo.sh` | 1 | VI | ready (Tier-1 checks pre-wired; uncomment Tier-2 checks once live) |

## Day one checklist

Straight from the Playbook's adoption path — an afternoon, not a sprint:

1. Pick a license deliberately. Don't inherit one by default.
2. Fill the `justfile` universal core verbs (`dev`, `build`, `test`, `lint`,
   `fmt`, `typecheck`, `check-drift`, `reset`, `version`, `deps-check`,
   `deps-update`) for your stack, and keep or delete the optional service verbs
   (`up`, `down`, `migrate`, `health`, `e2e`) to match your archetype.
3. Fill the linter, formatter, and `check-drift` hooks in
   `.pre-commit-config.yaml`; leave `gitleaks` and `agent-file-sync` as-is.
4. Fill the Tier-2 CI steps in `.github/workflows/ci.yml` (`lint`, `typecheck`,
   `check-drift`, `unit-tests`, `integration-tests`) and uncomment their check
   names in `ops/bootstrap-repo.sh`.
5. Fill in `CLAUDE.md` — it ships as the agent-context template; replace every
   `[PLACEHOLDER]` and delete the guidance comments as you go.
6. Commit. Run `ops/bootstrap-repo.sh` and `just doctor` to verify everything is
   green.

## Why any of this

Every file here is an instance of a pillar in
[`docs/Practices-Playbook.md`](docs/Practices-Playbook.md). When a convention
in this kit looks arbitrary, that document is the rationale — read it before
changing the shape of anything.
