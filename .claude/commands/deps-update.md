---
description: Upgrade the lockfile, rebuild, run tests — stops on regression
---

You are running the `/deps-update` skill. WRITES to the lockfile and rebuilds
the environment. **Never commits** — it leaves a reviewable diff for the
human to inspect and commit themselves.

## 1. Run the shared upgrade flow

Delegate to `just deps-update` (Practices Playbook Pillar V — human and agent
run the exact same script):

```bash
just deps-update
```

`just deps-update` enforces the project's asymmetric rollback contract:

1. **Clean working tree required** — aborts if `git status --porcelain` is
   non-empty so the lockfile diff starts from a clean baseline.
2. **Upgrade the lockfile** — updates pinned dependencies and reports what
   moved.
3. **Rebuild (`just build`)** — **on build failure**, rolls back the lockfile
   (`git checkout -- [lockfile]`), reports the failing package(s), and stops.
4. **Run tests (`just test`)** — **on test failure**, leaves the lockfile diff
   in place so the human can inspect exactly what changed, prints the failing
   tests, and stops.

## On success

Report:

- Number of packages upgraded, with any load-bearing ones called out by name.
- Test result summary.
- A reminder that the lockfile is modified and uncommitted — review the diff,
  then commit it yourself. This skill never commits.
