#!/usr/bin/env bash
# Shared paths and environment for boreal-plots conda packaging scripts.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

# shellcheck source=../site_env.sh
source "${ROOT}/scripts/site_env.sh"

if [[ -z "${CMC_VIZ_PUBLISH_DIR:-}" && -n "${CMC_PUBLISH_DIR:-}" ]]; then
  export CMC_VIZ_PUBLISH_DIR="${CMC_PUBLISH_DIR}"
fi
if [[ -z "${CMC_PUBLISH_DIR:-}" && -n "${CMC_VIZ_PUBLISH_DIR:-}" ]]; then
  export CMC_PUBLISH_DIR="${CMC_VIZ_PUBLISH_DIR}"
fi
export CMC_VIZ_PUBLISH_DIR="${CMC_VIZ_PUBLISH_DIR:-}"
export CMC_PUBLISH_DIR="${CMC_PUBLISH_DIR:-}"
export CMC_VIZ_PUBLISH_GROUP="${CMC_VIZ_PUBLISH_GROUP:-}"
export CMC_VIZ_PUBLISH_SSH_TARGET="${CMC_VIZ_PUBLISH_SSH_TARGET:-}"
if [[ -n "${CMC_VIZ_PUBLISH_DIR}" ]]; then
  export CMC_VIZ_PROD_CHANNEL="${CMC_VIZ_PROD_CHANNEL:-file://${CMC_VIZ_PUBLISH_DIR}}"
else
  export CMC_VIZ_PROD_CHANNEL="${CMC_VIZ_PROD_CHANNEL:-}"
fi
export CMC_VIZ_MAX_CHANNEL="${CMC_VIZ_MAX_CHANNEL:-https://conda.modular.com/max-nightly}"

_resolve_conda_output() {
  local candidate="${1:-${ROOT}/build/channel}"
  mkdir -p "${candidate}"
  (cd "${candidate}" && pwd)
}

export CMC_VIZ_CONDA_OUTPUT="${CMC_VIZ_CONDA_OUTPUT:-${ROOT}/build/channel}"
CMC_VIZ_CONDA_OUTPUT="$(_resolve_conda_output "${CMC_VIZ_CONDA_OUTPUT}")" || exit 1
export CMC_VIZ_CONDA_OUTPUT
export CMC_VIZ_TEST_ENV="${CMC_VIZ_TEST_ENV:-boreal-plots-test-${CI_JOB_ID:-local}}"
export CMC_VIZ_PYTHON_VERSIONS="${CMC_VIZ_PYTHON_VERSIONS:-3.12}"
export CMC_VIZ_PKG_PREFIXES="${CMC_VIZ_PKG_PREFIXES:-boreal-plots}"

conda_ci_channel_args() {
  CONDA_CI_CHANNEL_ARGS=(-c fortiers -c conda-forge)
  if [[ "${CONDA_USE_PROD_CHANNEL:-0}" == "1" && -n "${CMC_VIZ_PUBLISH_DIR}" && -d "${CMC_VIZ_PUBLISH_DIR}/noarch" ]]; then
    CONDA_CI_CHANNEL_ARGS=(-c "${CMC_VIZ_PROD_CHANNEL}" "${CONDA_CI_CHANNEL_ARGS[@]}")
  fi
}

load_mamba() {
  local mamba_dot="${CMC_MAMBA_DOT:-${CMC_VIZ_MAMBA_DOT:-}}"
  if command -v conda >/dev/null 2>&1; then
    return 0
  fi
  if [[ -z "${mamba_dot}" || ! -e "${mamba_dot}" ]]; then
    return 0
  fi
  local restore_u=0
  [[ $- == *u* ]] && restore_u=1
  set +u
  # shellcheck disable=SC1090
  . r.load.dot "${mamba_dot}"
  (( restore_u )) && set -u
}

export CONDA_TEST_PKG="boreal-plots"
export CONDA_TEST_PKG_NOARCH=1
export CONDA_TEST_USE_PROD_STACK=0
export CONDA_TEST_CHANNEL="${CMC_VIZ_CONDA_OUTPUT}"
export CONDA_TEST_PROD_CHANNEL="${CMC_VIZ_PROD_CHANNEL}"
export CONDA_TEST_MAX_CHANNEL="${CMC_VIZ_MAX_CHANNEL}"
# shellcheck source=pixi_test_common.sh
source "${ROOT}/scripts/conda/pixi_test_common.sh"

cmc_viz_python() {
  if command -v pixi >/dev/null 2>&1 && [[ -f "${ROOT}/pyproject.toml" ]]; then
    pixi run -e packaging python "$@"
  else
    python3 "$@"
  fi
}

has_built_conda_pkg() {
  local root="${1:-${CMC_VIZ_CONDA_OUTPUT}}"
  local prefix
  for prefix in ${CMC_VIZ_PKG_PREFIXES}; do
    shopt -s nullglob
    local files=("${root}/noarch/${prefix}"-*.conda "${root}/linux-64/${prefix}"-*.conda)
    shopt -u nullglob
    if [[ ${#files[@]} -gt 0 ]]; then
      return 0
    fi
  done
  return 1
}

cleanup_test_env() {
  pixi_conda_test_cleanup_all
}

require_publish_dir() {
  if [[ -z "${CMC_VIZ_PUBLISH_DIR:-}" ]]; then
    echo "Set CMC_PUBLISH_DIR / publish_dir (site.local.yaml) or CMC_VIZ_PUBLISH_DIR" >&2
    return 1
  fi
}
