> Status: adopted | Audience: anyone designing a feature or stakeholder doc |
> See also: [Stakeholders/Photographer.md](Stakeholders/Photographer.md),
> [Architecture.md](Architecture.md)

# Philosophy

## The guiding principle

> Keep Immich as the live media catalog and on-disk `.xmp` sidecars as the
> portable source of truth—never force a choice between Immich and desktop
> tools like Lightroom.

Every design decision, UI workflow, and sync mechanism must trace back to this
principle. Any mutation performed in `immich-add-ons` must leave Immich's API
state and on-disk sidecars consistent, or fail loudly before diverging.

## The stakeholder contract

Every role under `Stakeholders/` defines:

1. **Domain of awareness** — what this role must stay aware of to act.
2. **Data this role keeps current** — what this role owns as source of truth.
3. **Value this role receives** — what this role gets back for the upkeep asked.

## The design failure test

> If `immich-add-ons` asks a photographer to re-curate metadata in two places,
> silently drops sidecar writes, or corrupts existing edits on disk, the design
> has failed.

## Stakeholder summary matrix

| Role | Expected awareness | Expected action | Not expected to |
| --- | --- | --- | --- |
| [Photographer](Stakeholders/Photographer.md) | Queue criteria, star/tag meaning, volume path mapping | Cull, rate, tag, and verify sidecar sync status | Manually copy ratings between Immich and Lightroom or touch raw Immich DB tables |
