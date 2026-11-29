> Status: [FILL: draft / adopted] | Audience: anyone writing or reviewing a
> change | See also: [Getting-Started.md](Getting-Started.md)

# Testing

## The three tiers

```text
tests/unit/          Fast, isolated, pure logic — no external I/O
tests/integration/   Real interactions against the real primary boundary
tests/e2e/           Full workflow driven like a real user or consumer
```

The suite is weighted deliberately toward **integration**: testing real behavior
across real boundaries catches the most failures for the least fragility. Unit
tests earn their place on pure logic with enough branches to matter; e2e tests
earn theirs on critical end-to-end workflows.

How the tiers map across project archetypes:

- **Webapp / service:**
  - `unit/`: pure domain/formatting/validation logic.
  - `integration/`: real HTTP/RPC request-response cycles against the **real**
    datastore engine (same major version as production).
  - `e2e/`: full stack driven in a real browser + accessibility checks (`axe` or
    equivalent) against the built stylesheet.
- **Library / package:**
  - `unit/`: internal helpers and edge-case branches.
  - `integration/`: public API workflows exercising real filesystems, subprocesses,
    or wire protocols without mocking core behavior.
  - `e2e/`: building the distributable artifact (`just build`), installing it
    into a clean consumer environment, and running real consumer smoke tests.
- **Native / desktop / mobile app:**
  - `unit/`: state/view-model/domain logic.
  - `integration/`: persistence, IPC, and platform subsystem integration against
    the real target runtime.
  - `e2e/`: UI automation / simulator workflows against the built app +
    accessibility checks on the real view hierarchy.

## Acceptance-first workflow

Outside-in, in this order:

1. Write the acceptance test from the requirement itself. Watch it fail
   honestly — a green test at this step means it isn't testing anything.
2. Write the integration test for the slice underneath.
3. Write unit tests for logic with real edge cases.
4. Write code until everything is green.
5. Run the contract/schema-drift check (`just check-drift`) — definitions and
   generated/committed artifacts must still agree.

## Never mock the primary boundary under test

Tests exercise the real boundary at target parity — never a lighter substitute
or an in-memory stand-in for the component whose behavior matters:

- For **data-backed apps**, run the real datastore engine at the production major
  version (containers make this cheap).
- For **libraries**, exercise real public entry points, real filesystem/OS
  behavior, and clean artifact installs.
- For **native apps**, test against the real local store, IPC layer, and target
  OS/simulator runtime.

Substitutes let schema changes, serialization quirks, and platform differences
lie.

## Guardian suites

Logic whose silent failure would be expensive — money math, scheduling,
numerical kernels, anything feeding a report someone trusts — gets a **named
guardian suite**: a dedicated, edge-case-heavy test module for that one
computation.

**Standing rule: change the computation, update its guardian in the same
change.** A crash is cheap to notice; a wrong number is not.

| Suite | What it protects |
| --- | --- |
| [FILL: list your guardian suites here] | [FILL: the computation it guards] |

## Determinism

Freeze time; seed randomness. A test that passes sometimes is a test that
tells you nothing.

## No silent skips

No test is skipped without a reason string linking the issue that will
unskip it. A skip with no reason is a failure with a snooze button.

## Coverage is a ratchet

CI enforces a coverage floor that only ever rises. Nobody chases the number
up for its own sake, and nobody lets it fall — the floor moves in one
direction.

## Accessibility gate

If there is a UI (web or native), an accessibility check (`axe` or platform
equivalent) runs against the real built stylesheet or view hierarchy as a gate,
not a suggestion.

## Running the suite

```bash
just test              # all tiers
just test unit         # unit tier only
just test integration  # integration tier only
just test e2e          # end-to-end tier only (or `just e2e`)
just check-drift       # verify schemas/contracts/generated artifacts match
```

See `docs/development/Getting-Started.md` for environment setup if a tier
requires running services or a built artifact.
