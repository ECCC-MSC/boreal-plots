# Grids and yin-yang

boreal-plots must handle every grid type **aether** supports. Grid science stays in
aether / boreal-io; boreal-plots applies a **viz `subgrid` policy** and calls into those APIs.

## Supported grtyp (via aether)

`A B E G L M N O S T U Y Z # RG X !` — see aether `grids.registry`.

boreal-io attaches `lon`/`lat` (and rotated / PS coords) when opening FST.
Plot routing uses Dataset `attrs["grtyp"]` and coordinate presence.

## Plot modes

| Mode | When | Backend notes |
|------|------|----------------|
| Geographic platecarrée | Lon/lat present; default for L/global | cartopy / GeoViews |
| Native rotated | Rotated-pole grids (E/Z-style) | Optional `projection: native` |
| PS projected | Polar stereographic | cartopy Stereographic |
| U dual-panel | `subgrid: both` | Side-by-side yin \| yang in each panel's rotated frame |
| U single panel | `subgrid: yin` or `yang` | One panel only |
| Mesh / tripcolor | Unstructured / gallery | Rare; `mesh: true` |

## What yin and yang are

RPN **`grtyp=U`** is a Yin–Yang (YY) composite: **two overlapping rotated-pole
panels** (each like a limited-area **E**-style mesh) stacked into one supergrid.

| Piece | Role |
|-------|------|
| **Yin** | First panel along the stacked `j` axis (`j < yin_ny`); has its own rotated pole (`yin_pole` / `rotated_pole_yin`) |
| **Yang** | Second panel (`j ≥ yin_ny`); own pole (`yang_pole` / `rotated_pole_yang`), typically complementary orientation |
| **`yin_ny`** | Row count of the yin panel; split point for viz and panel-wise remap |
| **Overlap** | Both panels cover a large fraction of the globe (including Canada). Neither is a “Canada grid”. Overlap is intentional so the pair tiles the sphere without polar singularities of a single lat–lon mesh |
| **MaskYY** | Ownership mask for *integrals* (librmn / georef): yin-priority window on yin rotated axes (`AX ∈ [45, 315]`, `AY ∈ [-45, 45]`). Attached in boreal-io as `yin_yang_mask` when requested — not a plot default that picks “Canada” |

boreal-io open API (aligned names):

```python
open_fst(..., subgrid="all" | "yin" | "yang", yin_yang_mask=False)
```

- `"all"` — stacked U supergrid (both panels in one array).
- `"yin"` / `"yang"` — single panel with that panel’s CF CRS.

aether: do **not** treat stacked U as one flat lat–lon field. Remap with
`Regridder.from_yin_yang(ds_yin, ds_yang, dst)` (panel footprints + MaskYY /
closer-panel merge). Native viz: split at `yin_ny` (aether `u_panels` /
`geo_mesh`) — never stitch yin|yang into one PlateCarree `pcolormesh`.

## U-grid `subgrid` policy (boreal-plots)

PlotSpec / API argument — **only** these values (no `canada`):

| Value | Behavior |
|-------|----------|
| `yin` (**default**) | Plot / prepare yin panel only (matches boreal-io `"yin"`) |
| `yang` | Yang panel only |
| `both` | Dual-panel native view (yin \| yang side by side), or stacked prep when the backend needs both for aether stitch→destination |

Notes:

1. Canada (and most mid-latitudes) appears on **both** panels; choosing yin vs yang
   changes orientation and which overlap cells you see, not “Canada vs rest of world”.
2. For a **single seamless geographic** map of the globe or a region, regrid with
   aether `from_yin_yang` onto L/PS (or zoom `extent`) — that is remapping, not a
   third `subgrid` enum.
3. Map boreal-plots `both` → boreal-io `all` when opening; map `yin`/`yang` through unchanged.
4. Wind: panel-wise aether paths / `apply_uv` after `from_yin_yang`; never raw
   grid-relative UV on a geographic axes from a half-U field without conversion.

## Prep pipeline (`boreal.plots.grid.prepare`)

```text
da/ds + subgrid + projection
    → detect grtyp
    → if U: yin | yang | both (split / dual / pass to from_yin_yang)
    → ensure lon/lat (or native rlon/rlat) for the chosen mode
    → return PlotReady(field, crs_info, extras)
```

Weights: reuse aether parquet weight files when batching many vars on the same
grid pair (`reuse_weights=True`).

## Non-goals

- Implementing new grid types (aether).
- A `subgrid="canada"` heuristic (incorrect framing of YY). Use PlotSpec
  `extent: Canada` (named presets in [plot-types/maps.md](plot-types/maps.md)).
- Silent global regrid on every quick plot (expensive) — only when the user asks
  for a remapped destination / extent.
- Replacing boreal-io `merge_yin_yang_datasets` / MaskYY.
