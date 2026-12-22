# Metadata and colormaps

boreal-plots is metadata-aware: boreal-io attrs drive titles, units, and default fills.

## Attrs we read

Prefer twins documented in boreal-io `METADATA_PLAN.md` / `ATTR_TWINS`.

| Need | Keys (priority order) |
|------|------------------------|
| Nomvar / catalog key | `fst_nomvar`, `nomvar` |
| Display name | `long_name`, `standard_name`, nomvar |
| Units | `units`, `unit` |
| Vertical label | vertical coord `attrs`, `fst_ip1`, `fst_ip1_kind` |
| Time / lead | `time`, `forecast_period`, `forecast_hour`, `fst_ip2` |
| Grid | Dataset `grtyp`, `grid`, `ni`, `nj` |
| Ensemble | `realization` / member coord, `fst_*` |

Dataset-level: `Conventions`, `forecast_reference_time`, `fst_etiket`.

## Title recipe (default)

```text
{long_name or nomvar} ({units}) | {level_label} | {time_or_lead} | {etiket?}
```

Overrides: PlotSpec `title` replaces the whole string; partial format hooks may come later.

## Colormap resolution

```text
PlotSpec.cmap
    │ if set → boreal.colormaps[name] or matplotlib name
    ▼ if null
boreal.colormaps.get(fst_nomvar)
    │ GeoMet-first LINEAR default from nomvar.json
    ▼ optional
PlotSpec.cmap_origin → filter search to geomet | spi | cmc_wms
```

API:

```python
import boreal.colormaps as cmc

cmap = cmc.get(da.attrs["fst_nomvar"])   # preferred
# exact style: cmc["TEMPERATURE-LINEAR"]
# origin: cmc.origin("spi")
```

Use `cmap.mpl` / `cmap.norm` / `cmap.mpl_name` for matplotlib;
`boreal.colormaps` HV registration (`cmc.IDENT`) for HoloViz.

### Current nomvar defaults (boreal-colormaps)

| Nomvar | Default style (GeoMet) |
|--------|------------------------|
| TT | TEMPERATURE-LINEAR |
| TD | DEWPOINT |
| HU | HUMIDITYSPEC-LINEAR |
| HR | RelativeHumidity_0to100Pct |
| GZ | GEOPOTENTIALHEIGHT-LINEAR |
| PN | Pressure_940to1080mb |
| PR | CAPA24-LINEAR |
| UU / VV / WSPEED | WINDSPEEDKNOTS-LINEAR |
| WD / WDIR | WDIR6-LINEAR |

Unlisted nomvars: keyword/unit search, else a neutral sequential cmap + warning.

## Units and norms

- If cmap `kind=="discrete"` / boundary → use `BoundaryNorm` (or HV equivalent).
- Respect `vmin`/`vmax` from PlotSpec over cmap bounds when set.
- Do not silently convert K↔°C; if units imply mismatch with cmap, warn.

## Open-data mapping

When boreal-io `open_data_mapping=True`, variables may be renamed (`TT` → `AirTemp`)
but `fst_nomvar` remains. **Always key colormaps on `fst_nomvar`**, not the
Python variable name.

## Failure modes

| Case | Behavior |
|------|----------|
| No `fst_nomvar` | Try `nomvar` attr, then `da.name`; else title from name/`"field"`, cmap **`viridis`** + `UserWarning` (`MetaStyle.warning` set, `cmap` is `None`, `mpl_name="viridis"`) |
| Unknown nomvar | `cmc.get` raises → same **viridis** fallback + warning |
| `cmap_origin` set, no match | Search within `cmc.origin(...)`; miss → viridis + warning |
| Explicit bad `cmap` | Raise `ValueError` |

Implemented by `boreal.plots.meta.resolve(da, spec=None)`.
