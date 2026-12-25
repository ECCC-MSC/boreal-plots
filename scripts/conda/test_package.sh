#!/usr/bin/env bash
# Install boreal-plots from indexed build/channel via pixi; run tests.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=env_common.sh
source "${ROOT}/scripts/conda/env_common.sh"

ensure_pixi_ci
conda_ci_channel_args

FAIL=0
PASS=0
log_pass() { echo "PASS: $*"; PASS=$((PASS + 1)); }
log_fail() { echo "FAIL: $*"; FAIL=$((FAIL + 1)); }

if ! has_built_conda_pkg "${CMC_VIZ_CONDA_OUTPUT}"; then
  echo "No boreal-plots conda packages under ${CMC_VIZ_CONDA_OUTPUT}/{noarch,linux-64}" >&2
  exit 1
fi
if [[ ! -f "${CMC_VIZ_CONDA_OUTPUT}/noarch/repodata.json" && ! -f "${CMC_VIZ_CONDA_OUTPUT}/linux-64/repodata.json" ]]; then
  echo "Missing repodata.json; run index_channel before conda-test" >&2
  exit 1
fi

unset LD_LIBRARY_PATH
pixi_conda_test_cleanup_all

for py in ${CMC_VIZ_PYTHON_VERSIONS}; do
  echo "=== Python ${py} (pixi) ==="
  work=$(pixi_conda_test_workdir "${py}")

  # Unit tests need the mpl + HoloViz stacks and published boreal siblings.
  write_pixi_conda_test_manifest "${work}" "${py}" \
    'pytest = "*"' \
    'matplotlib = ">=3.8"' \
    'cartopy = "*"' \
    'polars = "*"' \
    'pyarrow = "*"' \
    'holoviews = ">=1.23,<1.24"' \
    'hvplot = ">=0.12,<0.13"' \
    'geoviews = ">=1.15,<1.16"' \
    'bokeh = ">=3.7,<3.10"' \
    'panel = ">=1.9,<1.10"' \
    'boreal-colormaps = ">=2026.11.3"' \
    'boreal-io = ">=2026.12.10"' \
    'aether = ">=2026.12.4"' \
    'max = "==26.8.0.dev2026111105"' \
    "$(pixi_conda_test_pkg_dep "${py}")"

  if ! pixi_conda_test_install "${work}"; then
    log_fail "pixi install python=${py}"
    pixi_conda_test_cleanup "${work}"
    continue
  fi

  if pixi_conda_test_run "${work}" python -c "import boreal.plots as cv; print(cv.__version__, cv.__file__)"; then
    log_pass "import boreal.plots py${py}"
  else
    log_fail "import boreal.plots py${py}"
    pixi_conda_test_cleanup "${work}"
    continue
  fi

  echo "=== pytest python ${py} ==="
  if pixi_conda_test_run "${work}" env -u PYTHONPATH PYTHONNOUSERSITE=1 \
    pytest -vrf "${ROOT}/tests"; then
    log_pass "pytest unit py${py}"
  else
    log_fail "pytest unit py${py}"
  fi

  pixi_conda_test_cleanup "${work}"
done

echo "=== boreal-plots conda test summary: ${PASS} passed, ${FAIL} failed ==="
[[ "${FAIL}" -eq 0 ]]
