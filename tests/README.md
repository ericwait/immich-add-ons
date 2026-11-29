<!--
Quick orientation for this directory. The full testing philosophy —
acceptance-first workflow, guardian suites, determinism, the coverage
ratchet — lives in docs/development/Testing.md. This file just orients you
inside tests/ itself.
-->

# Tests

Three tiers, weighted deliberately toward the middle one:

- **`unit/`** — fast, pure logic. No datastore, no network, no external I/O.
  Cheap enough to run on every keystroke.
- **`integration/`** — real workflows against the **real primary boundary**:
  the production-parity datastore engine for webapps/services, real public API
  and filesystem/protocol interactions for libraries, or real persistence/IPC
  for native apps. This is where most of the suite lives on purpose:
  integration tests catch the most failures for the least fragility.
- **`e2e/`** — drives the real built artifact like a user or consumer: full
  browser/UI workflows (with accessibility gates) for apps, or clean-environment
  package install + import smoke tests for libraries.

See [`docs/development/Testing.md`](../docs/development/Testing.md) for the
full philosophy: acceptance-first (behavior test before code), named guardian
suites for load-bearing computations, determinism (frozen time, seeded
randomness), and the coverage ratchet (a floor that only ever rises).

## Two rules, absolute, no exceptions

- **Never mock the primary boundary under test.** A lighter substitute lets
  schema changes, serialization quirks, and platform behavior lie. Containers,
  temp workspaces, and simulators make real boundaries cheap; there's no longer
  a good excuse.
- **No skipped test without a reason string linking an issue.** A skip with
  no paper trail is a silent, permanent hole in the suite.
