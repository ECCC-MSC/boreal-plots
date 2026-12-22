# PlotSpec config schema

Canonical configuration for `plot` / `compose` / `batch`. Accepted as:

- `dict`
- YAML file path (`.yaml` / `.yml`)
- `PlotSpec` dataclass (after normalize)

Unknown keys: **error** in strict mode (default); warn+ignore if `strict: false`.

## Top-level keys

| Key | Type | Default | Meaning |
|-----|------|---------|---------|
| `version` | int | `1` | Schema version |
| `kind` | str | `"map"` | `map` \| `tephigram` \| `hodograph` \| `meteogram` \| `spectrum` \| `series` |
| `backend` | str | `"mpl"` | `mpl` \| `hv` |
| `var` | str \| null | null | Dataset variable name or nomvar match |
| `title` | str \| null | null | Override; else from metadata |
| `strict` | bool | true | Reject unknown keys |

## Selection

| Key | Type | Default | Meaning |
|-----|------|---------|---------|
| `sel` | mapping | `{}` | Exact `da.sel(**sel)` |
| `isel` | mapping | `{}` | `da.isel(**isel)` |
| `time` | any | null | Shortcut → `sel.time` / lead |
| `level` | any | null | Shortcut → vertical / pressure |
| `member` | any | null | Ensemble member |

Batch expands dims listed in the batch call; do not put fan-out lists inside a single-plot spec unless using compose.

## Style / colormap

| Key | Type | Default | Meaning |
|-----|------|---------|---------|
| `cmap` | str \| null | null | Style name, `cmc.*`, or null → auto from nomvar |
| `cmap_origin` | str \| null | null | `geomet` \| `spi` \| `cmc_wms` filter |
| `vmin` / `vmax` | float \| null | null | Color limits |
| `norm` | str \| null | null | `linear` \| `boundary` \| auto from cmap kind |
| `levels` | list \| int \| null | null | Contour / boundary levels |
| `extend` | str | `"neither"` | Colorbar extend |

## Map-specific (`kind: map`)

| Key | Type | Default | Meaning |
|-----|------|---------|---------|
| `projection` | str | `"auto"` | `auto` \| `platecarree` \| `native` \| cartopy name |
| `subgrid` | str | `"yin"` | `yin` \| `yang` \| `both` (U-grid only) |
| `coastlines` | bool | true | Draw coasts |
| `gridlines` | bool | true | Lon/lat labels + light grid |
| `subtitle` | str \| null | null | Gray left subtitle under title |
| `brand` | bool | true | ECCC bilingual lockup (top-right) |
| `features` | list | `[]` | Extra cartopy/geoviews features |
| `mesh` | bool | false | Tripcolor / mesh (gallery-style) |
| `overlays` | list | `[]` | See below |
| `colorbar` | bool \| mapping | true | Show / configure colorbar |
| `extent` | str \| list \| null | null | Named preset (`Canada`, `quebec`, `bc`, …) or `[lon0, lon1, lat0, lat1]`; see [plot-types/maps.md](plot-types/maps.md) |
| `experimental` | bool | false | Gate experimental overlays (e.g. `stream`) |

### Overlay entries

```yaml
overlays:
  - type: isolines
    var: PN          # optional; default same field
    levels: 10
    simplify: 0.0   # keep 0 for regional domains; high values collapse to diagonals
    color: k        # solid single color
  - type: barbs
    u: UU
    v: VV
    stride: 8
  - type: extrema
    min_prominence: 4
  - type: contour
    var: GZ
    levels: [540, 552, 564]
  - type: stream    # requires experimental: true; mpl regular lat/lon only
    u: UU
    v: VV
    density: 1.2
```

Geometry from **aether** (isolines / barbs / extrema); `stream` is experimental
mpl `streamplot`. See [plot-types/maps.md](plot-types/maps.md).

## Sounding / series / spectrum

See [plot-types/sounding.md](plot-types/sounding.md),
[plot-types/series.md](plot-types/series.md),
[plot-types/spectra.md](plot-types/spectra.md) for kind-specific keys
(`point`, `p_top`, `k_ref_slope`, …).

## Output (batch / save)

| Key | Type | Default | Meaning |
|-----|------|---------|---------|
| `savefig` | mapping \| null | null | `{path, dpi, bbox_inches, format}` |
| `path_template` | str \| null | null | For batch: `{nomvar}`, `{lead}`, `{level}`, `{time}` |

## Compose document

A compose YAML may be a list of specs or:

```yaml
version: 1
layout: "2x2"          # or [2, 2] or "1x4"
backend: mpl
panels:
  - kind: map
    var: TT
  - kind: map
    var: UU
    overlays: [{type: barbs, u: UU, v: VV}]
  - kind: map
    var: PN
    overlays: [{type: isolines, levels: 12}]
  - kind: map
    var: GZ
```

## Example — single map

```yaml
version: 1
kind: map
backend: mpl
var: TT
level: 850
subgrid: yin
cmap: null                 # auto GeoMet temperature
coastlines: true
overlays:
  - type: isolines
    var: GZ
    levels: [120, 130, 140, 150]
savefig:
  path: out/tt_850.png
  dpi: 150
```

## Example — batch driver

Python:

```python
cv.batch(ds, "tt_map.yaml", dims=["time", "vertical"], workers=16,
         out_dir="out/{lead:03d}/TT_{level}.png")
```

YAML stays a single-panel spec; fan-out is the `batch` API, not the YAML.

## Validation rules

1. `kind` required after normalize (default `map`).
2. Overlay `type` in allow-list.
3. `subgrid` in `{yin, yang, both}`.
4. `backend` in `{mpl, hv}`.
5. If `var` missing and Dataset has one data var → use it; else error.
