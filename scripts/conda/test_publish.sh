#!/usr/bin/env bash
# Consumer-style validation: install boreal-plots from a channel and run tests.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=env_common.sh
source "${ROOT}/scripts/conda/env_common.sh"

ensure_pixi_ci

SOURCE="${CMC_VIZ_TEST_PUBLISH_SOURCE:-prod}"
PY="${CMC_VIZ_TEST_PUBLISH_PYTHON:-3.12}"
PY="${PY%% *}"

FAIL=0
PASS=0
log_pass() { echo "PASS: $*"; PASS=$((PASS + 1)); }
log_fail() { echo "FAIL: $*"; FAIL=$((FAIL + 1)); }

assert_installed_package() {
  local work="$1"
  pixi_conda_test_run "${work}" python -c "
from pathlib import Path
import boreal.plots as cv

path = Path(cv.__file__).resolve()
text = str(path)
print(f'boreal-plots {cv.__version__} @ {path}')
if '/src/boreal/plots/' in text or text.endswith('/src/boreal/plots/__init__.py'):
    raise SystemExit('refusing editable/repo src import: ' + text)
if 'site-packages' not in text:
    raise SystemExit('expected site-packages install, got: ' + text)
"
}

run_full_pytest() {
  local work="$1"
  echo "=== pytest (consumer gate) ==="
  pixi_conda_test_run "${work}" env -u PYTHONPATH PYTHONNOUSERSITE=1 \
    pytest -vrf "${ROOT}/tests"
}

setup_from_channel() {
  local channel_root="$1"
  local label="$2"

  if ! has_built_conda_pkg "${channel_root}"; then
    echo "No boreal-plots packages under ${channel_root}" >&2
    return 1
  fi
  if [[ ! -f "${channel_root}/noarch/repodata.json" && ! -f "${channel_root}/linux-64/repodata.json" ]]; then
    echo "Missing repodata.json in ${channel_root}; reindex required" >&2
    return 1
  fi

  echo "=== test-publish from ${label} (${channel_root}) py${PY} ==="
  unset LD_LIBRARY_PATH
  export CONDA_TEST_CHANNEL="${channel_root}"
  export CONDA_TEST_USE_PROD_STACK=0
  if [[ "${label}" == "prod" ]]; then
    export CONDA_TEST_PROD_CHANNEL=""
  else
    export CONDA_TEST_USE_PROD_STACK=1
    export CONDA_TEST_PROD_CHANNEL="${CMC_VIZ_PROD_CHANNEL}"
  fi

  work=$(pixi_conda_test_workdir "${PY}")
  work="${work}-${SOURCE}"
  rm -rf "${work}"

  write_pixi_conda_test_manifest "${work}" "${PY}" \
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
    "$(pixi_conda_test_pkg_dep "${PY}")"

  if [[ "${label}" == "prod" ]]; then
    cat > "${work}/pixi.toml" <<EOF
[workspace]
channels = ["file://${channel_root}", "https://conda.modular.com/max-nightly", "fortiers", "conda-forge"]
platforms = ["linux-64"]
channel-priority = "disabled"

[dependencies]
python = "${PY}.*"
pytest = "*"
matplotlib = ">=3.8"
cartopy = "*"
polars = "*"
pyarrow = "*"
holoviews = ">=1.23,<1.24"
hvplot = ">=0.12,<0.13"
geoviews = ">=1.15,<1.16"
bokeh = ">=3.7,<3.10"
panel = ">=1.9,<1.10"
boreal-colormaps = ">=2026.11.3"
boreal-io = ">=2026.12.10"
aether = ">=2026.12.4"
max = "==26.8.0.dev2026111105"
$(pixi_conda_test_pkg_dep "${PY}")
EOF
    echo "  pixi manifest: ${work}/pixi.toml"
  fi

  if ! pixi_conda_test_install "${work}"; then
    log_fail "pixi install from ${label} py${PY}"
    return 1
  fi
  if assert_installed_package "${work}"; then
    log_pass "${label} package is site-packages install"
  else
    log_fail "${label} package origin check"
    pixi_conda_test_cleanup "${work}"
    return 1
  fi
  if run_full_pytest "${work}"; then
    log_pass "full pytest via ${label} package"
  else
    log_fail "full pytest via ${label} package"
  fi
  pixi_conda_test_cleanup "${work}"
  return 0
}

case "${SOURCE}" in
  prod)
    if ! setup_from_channel "${CMC_VIZ_PUBLISH_DIR}" "prod"; then
      echo "Publish first, or dress-rehearse with: CMC_VIZ_TEST_PUBLISH_SOURCE=build make test-publish" >&2
      FAIL=$((FAIL + 1))
    fi
    ;;
  build)
    if [[ ! -f "${CMC_VIZ_CONDA_OUTPUT}/noarch/repodata.json" && ! -f "${CMC_VIZ_CONDA_OUTPUT}/linux-64/repodata.json" ]]; then
      bash "${ROOT}/scripts/conda/index_channel.sh"
    fi
    setup_from_channel "${CMC_VIZ_CONDA_OUTPUT}" "build" || FAIL=$((FAIL + 1))
    ;;
  *)
    echo "Unknown CMC_VIZ_TEST_PUBLISH_SOURCE=${SOURCE} (use prod|build)" >&2
    exit 2
    ;;
esac

echo "=== boreal-plots test-publish summary: ${PASS} passed, ${FAIL} failed (source=${SOURCE}) ==="
[[ "${FAIL}" -eq 0 ]]
