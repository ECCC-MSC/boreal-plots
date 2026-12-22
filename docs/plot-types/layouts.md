# Plot types: layouts and compose

## Goal

Build multipanel products from a list of PlotSpecs (or YAML `panels:`) without
hand-written GridSpec boilerplate.

## API

```python
cv.compose(data, [spec_a, spec_b, spec_c, spec_d], layout="2x2")
cv.compose(data, "four_panel.yaml")
```

## Layout strings

| Value | Meaning |
|-------|---------|
| `"2x2"` | 2 rows × 2 cols |
| `"1x4"` / `"4x1"` | Strip |
| `[r, c]` | Explicit |
| `"stack"` | Vertical stack (meteogram-like) |

Panel count must equal `r * c` unless empty slots allowed (`None` panels).

## Shared elements

| Option | Behavior |
|--------|----------|
| `share_colorbar` | Single colorbar when all panels same cmap/units |
| `sharex` / `sharey` | Matplotlib share; HV `+` / Layout opts |
| `suptitle` | Figure-level title |
| `panel_labels` | `(a)(b)(c)(d)` — off by default |

## Data binding

- One `data` argument (Dataset or dict of Datasets keyed by panel).
- Each panel spec selects `var` / `sel` independently.
- Wind overlays may pull UU/VV from the same Dataset.

## Example — temperature / wind / pressure / height

```yaml
version: 1
layout: "2x2"
backend: mpl
suptitle: "Surface package"
panels:
  - kind: map
    var: TT
  - kind: map
    var: WSPEED
    overlays:
      - type: barbs
        u: UU
        v: VV
        stride: 10
  - kind: map
    var: PN
    overlays:
      - type: isolines
        levels: 12
  - kind: map
    var: GZ
    level: 500
```

## Nested compose

Out of scope for v1 — flatten to one GridSpec level only.

## Backend

M6: `backend="mpl"` only. HV compose is deferred (`ValueError`).

Live path: `boreal.plots.compose` → GridSpec + `draw_map_axes` per panel; example YAML
at `examples/four_panel.yaml`.

## Acceptance

1. Four map specs → one PNG 2×2.
2. YAML-only compose load.
3. Mixed kinds (map + spectrum) in one figure — deferred past M6 (maps only).
