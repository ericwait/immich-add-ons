---
description: Nuclear dev reset — drop local state/volumes, rebuild, reseed
---

You are running the `/dev-reset` skill. **DESTRUCTIVE.** This permanently
deletes local services, volumes, build caches, and any local data they hold.
There is no undo.

## 1. Explain, then confirm

Tell the user plainly what is about to be lost: for a service, all local
containers, volumes, and database state; for a library or native app, local
`build/`, `dist/`, virtualenvs, and in-tree compiled extensions; plus anything
not committed to git. Then ask verbatim:

> This will destroy your local environment and rebuild it from scratch. All
> local data will be lost. Continue? (yes/no)

Wait for an explicit `yes`. Anything else — abort and report "No changes
made."

## 2. Reset

Run `just reset`.

`just reset` itself prompts for a typed `yes` before it touches anything —
that is the recipe's own last line of defense for a human running it
directly at a terminal. You already obtained that same consent in step 1, so
auto-confirm the recipe's prompt rather than asking the user twice:

```bash
yes | just reset
```

Annotate this in your output: *"Auto-confirming `just reset`'s internal
prompt — consent was already obtained above; this is not a second,
independent authorization."* This is the auditable consent chain the
Playbook requires (Pillar V) — one real human confirmation, not a
rubber-stamped second one.

If `just reset` exits non-zero, stop and surface the raw error. Do not retry,
do not fall back to a manual teardown.

## 3. Verify

`just reset` invokes `just dev` after teardown. If `just health` is defined
and implemented for this project, run it once as a smoke test and report the
result.

## On success

Report what `just dev` built (URLs, credentials, or installed toolchain/build
status) and the `just health` result if applicable.

## On failure at any step

Stop immediately, print the raw error, and do not attempt to auto-recover.
Report exactly which step failed.
