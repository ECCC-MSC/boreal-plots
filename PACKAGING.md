# Packaging for boreal-plots

Canonical import: **`boreal.plots`**. Distro name: **boreal-plots**.

Pure Python **`noarch: python`** Conda package published via `CMDS/ci-components/conda-publish@v1.1.0`. CalVer tags: `v20YY.M.N` (`hatch-vcs`).

An optional first-party Apptainer `.sif` SSM app (`boreal-plots_<ver>_all.ssm`) can be built via the manual `ssm-build` CI job (`CMDS/ci-components/pixi-sif-ssm@v1.1.0`) from `packaging/ssm/pixi.toml` + `packaging/ssm/pixi.lock`.

## Local conda workflow

```bash
. r.load.dot "${PIXI_SSM:-}"
make conda-build
export TMPDIR=$HOME/tmp/boreal-plots-conda-test
mkdir -p "$TMPDIR"
make conda-test
make test-publish-build
```

## Channels

```toml
channels = [
  "https://conda.modular.com/max-nightly",
  "fortiers",
  "conda-forge",
]
channel-priority = "disabled"
```
