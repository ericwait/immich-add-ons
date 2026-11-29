---
description: Environment health check — read-only pass/fail punch list
---

You are running the `/doctor` skill. READ-ONLY. Do not modify anything, even
if a check fails — diagnosis only. If something is broken, the human decides
what to do; you report, you don't repair.

## Run the shared health check

This skill is a thin wrapper over `just doctor` (Practices Playbook Pillar V —
nothing is agent-only; human and agent execute the exact same script):

```bash
just doctor
```

## Output

Surface the markdown table and verdict line printed by `just doctor` verbatim.
If `just doctor` exited non-zero, do not attempt a fix and do not suggest fixes
inline in the table — the detail column states what is wrong, not what to do
about it.
