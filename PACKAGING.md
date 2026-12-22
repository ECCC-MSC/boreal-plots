# Packaging for boreal-plots

Canonical import: **`boreal.plots`**. Distro name: **boreal-plots**.

Pure Python **noarch** conda package. CalVer tags: `v20YY.M.N` (hatch-vcs).
Do **not** create a release tag until you intend to publish.

## Local conda workflow

```bash
. r.load.dot "${PIXI_SSM:-}"
make conda-build
# /tmp is often tiny on login hosts — use a site filesystem for pixi envs
export TMPDIR=$HOME/tmp/boreal-plots-conda-test
mkdir -p "$TMPDIR"
make conda-test
make test-publish-build   # optional dress rehearsal
make publish-ssh          # developers not in the shared Unix publish group
```

Channel: ``publish_dir` in site.local.yaml`. No PyPI.
Dual-track: the channel maintainer prod + fortiers (when `ANACONDA_API_KEY` is set).

## Dev (editable)

```bash
. r.load.dot "${PIXI_SSM:-}"
pixi install -e dev
pixi run -e dev test
pixi run -e dev lint
```

## Consumer install

```bash
pixi add \
  -c "${CMC_PUBLISH_DIR:-}" \
  -c fortiers \
  -c conda-forge \
  boreal-plots
```

## First tag strategy

1. Land M1+ useful features on `main`.
2. Tag `v2026.10.0` (or next CalVer) when ready to publish — CI `conda-publish-stable` runs on that regex.
3. Until then, version resolves via hatch-vcs fallback / dirty `.dev` describe; do not publish `.dev` builds.
