# Milestones — master attack list

Work **one milestone at a time**. Open the matching file under
[milestones/](milestones/). Agents: read [AGENTS.md](../AGENTS.md) first.

| ID | Focus | Depends | Status |
|----|--------|---------|--------|
| [M0](milestones/M0-design-docs.md) | Design docs | — | done |
| [M1](milestones/M1-package-scaffold.md) | Package scaffold (pixi, hatch, CalVer, CI stubs) | M0 | done |
| [M2](milestones/M2-core-plotspec.md) | PlotSpec + metadata/colormap resolve | M1 | done |
| [M3](milestones/M3-matplotlib-maps.md) | Matplotlib maps | M2 | done |
| [M4](milestones/M4-holoviz-maps.md) | HoloViz maps | M2 | done |
| [M5](milestones/M5-overlays-soundings.md) | Isolines, barbs, tephi, hodo | M3 | done |
| [M6](milestones/M6-compose-batch.md) | Compose + batch parallel | M3 | done |
| [M7](milestones/M7-ops-catalog.md) | Vendored ops catalog + resolve | M1 | done |
| [M8](milestones/M8-ledger-notebooks.md) | Ledger + notebook helpers | M2 | done |
| [M9](milestones/M9-apps-gallery.md) | Panel apps, gallery, particle-stream bonus | M4–M5 | done |

## Suggested priority order after M0

1. M1 → M2 → M3 (first useful static maps)
2. M4 in parallel with M5 once M3 solid
3. M7 whenever ops UX is needed (can start right after M1)
4. M6 for production batch
5. M8 polish
6. M9 apps / bonus

## Definition of done (any milestone)

- [ ] Checklist in that `M*.md` all `[x]` or explicitly deferred with reason
- [ ] Design docs updated if API/contract changed
- [ ] Tests green via pixi (after M1)
- [ ] No drive-by work on the next milestone
