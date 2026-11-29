> Status: adopted | Audience: anyone writing or reviewing changes |
> See also: [Getting-Started.md](Getting-Started.md)

# Testing

## The test tiers

```text
tests/unit/          Pure logic: path mapping and XMP XML/namespace handling
tests/integration/   Real FastAPI + real SQLite + real disk XMP files + respx Immich mock + CLI
tests/e2e/           Built SPA static serving, health, and OpenAPI route parity
web/src/__tests__/   Vitest + Testing Library UI interaction & shortcut tests
```

## Boundary discipline

- **Never mock SQLite or the filesystem XMP writer** in integration tests —
  tests run against real SQLite migrations and real temporary directories on disk.
- Only the external remote Immich HTTP server is mocked (`respx`) so tests stay
  deterministic without requiring live mutations against your personal library.

## Guardian suites

| Suite | What it protects |
| --- | --- |
| [tests/unit/test_xmp.py](../../tests/unit/test_xmp.py) | Adobe/Lightroom + Immich XMP fidelity, `crs:*` preservation, atomic writes |
| [tests/unit/test_path_map.py](../../tests/unit/test_path_map.py) | `IMMICH_PATH_MAP` prefix matching and path traversal rejection |

## Running the suite

```bash
just test              # all Python tiers + Vitest frontend suite
just test unit         # unit tier only
just test integration  # integration tier only
just test e2e          # e2e tier only
just test web          # frontend Vitest suite only
just check-drift       # OpenAPI + generated TypeScript types parity
```
