#!/usr/bin/env bash
# Publish built packages to the institutional prod channel via SSH.
# Use when the local user cannot write the channel directly.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=env_common.sh
source "${ROOT}/scripts/conda/env_common.sh"

require_publish_dir || exit 1

SSH_TARGET="${CMC_VIZ_PUBLISH_SSH_TARGET:?set CMC_VIZ_PUBLISH_SSH_TARGET}"
PUBLISH_DIR="${CMC_VIZ_PUBLISH_DIR}"
PUBLISH_GROUP="${CMC_VIZ_PUBLISH_GROUP}"
MAMBA_DOT="${CMC_MAMBA_DOT:-${CMC_VIZ_MAMBA_DOT:?set CMC_MAMBA_DOT or CMC_VIZ_MAMBA_DOT}}"
ORDENV_PROFILE="${CMC_ORDENV_PROFILE:?set CMC_ORDENV_PROFILE}"

read -r -a CMC_VIZ_PKG_PREFIXES_ARR <<< "${CMC_VIZ_PKG_PREFIXES}"

if ! has_built_conda_pkg "${CMC_VIZ_CONDA_OUTPUT}"; then
  echo "No boreal-plots packages in ${CMC_VIZ_CONDA_OUTPUT}" >&2
  echo "Run: make conda-build" >&2
  exit 1
fi

bash "${ROOT}/scripts/conda/assert_release_version.sh"
bash "${ROOT}/scripts/conda/index_channel.sh"

BUILD_ABS="$(cd "${CMC_VIZ_CONDA_OUTPUT}" && pwd)"

echo "Publishing via SSH push as $(whoami) -> ${SSH_TARGET}"
echo "  source: ${BUILD_ABS}"
echo "  dest:   ${PUBLISH_DIR}"

ssh -o BatchMode=yes "${SSH_TARGET}" \
  "mkdir -p '${PUBLISH_DIR}/linux-64' '${PUBLISH_DIR}/noarch'"

copied=0
for subdir in linux-64 noarch; do
  src="${BUILD_ABS}/${subdir}"
  [[ -d "${src}" ]] || continue
  dest="${PUBLISH_DIR}/${subdir}"
  for prefix in "${CMC_VIZ_PKG_PREFIXES_ARR[@]}"; do
    shopt -s nullglob
    for artifact in "${src}/${prefix}"-*.conda; do
      name=$(basename "${artifact}")
      echo "  ${subdir}: ${name}"
      rsync -a --checksum "${artifact}" "${SSH_TARGET}:${dest}/"
      copied=$((copied + 1))
    done
    shopt -u nullglob
  done
done

if [[ "${copied}" -eq 0 ]]; then
  echo "No packages copied" >&2
  exit 1
fi

echo "Fixing perms + reindexing as ${SSH_TARGET}..."
ssh -o BatchMode=yes "${SSH_TARGET}" bash -s -- \
  "${PUBLISH_DIR}" \
  "${PUBLISH_GROUP}" \
  "${MAMBA_DOT}" \
  "${ORDENV_PROFILE}" \
  "${CMC_VIZ_PKG_PREFIXES}" \
  <<'REMOTE'
set -euo pipefail
PUBLISH_DIR="$1"
PUBLISH_GROUP="$2"
MAMBA_DOT="$3"
ORDENV_PROFILE="$4"
PKG_PREFIXES="$5"

for subdir in linux-64 noarch; do
  dest="${PUBLISH_DIR}/${subdir}"
  [[ -d "${dest}" ]] || continue
  for prefix in ${PKG_PREFIXES}; do
    shopt -s nullglob
    for artifact in "${dest}/${prefix}"-*.conda; do
      chgrp "${PUBLISH_GROUP}" "${artifact}" 2>/dev/null || true
      chmod g+rw,o+r "${artifact}"
    done
    shopt -u nullglob
  done
done

echo "Reindexing ${PUBLISH_DIR} as $(whoami)..."
set +u
# shellcheck disable=SC1091
. "${ORDENV_PROFILE}"
# shellcheck disable=SC1091
. r.load.dot "${MAMBA_DOT}"
set -u

if ! command -v conda >/dev/null 2>&1; then
  echo "conda not available after loading ${MAMBA_DOT}" >&2
  exit 1
fi

index_subdir_in_staging() {
  local sub="$1"
  local subpath="${PUBLISH_DIR}/${sub}"
  local staging
  staging=$(mktemp -d "${TMPDIR:-/tmp}/boreal-plots-index-${sub}.XXXXXX")
  mkdir -p "${staging}/${sub}"
  shopt -s nullglob
  local pkgs=("${subpath}"/*.conda)
  shopt -u nullglob
  if [[ ${#pkgs[@]} -gt 0 ]]; then
    cp -a "${pkgs[@]}" "${staging}/${sub}/"
  fi
  echo "  staging index ${sub} -> ${staging} (${#pkgs[@]} packages)"
  conda index --subdir "${sub}" "${staging}"
  for meta in repodata.json repodata_from_packages.json current_repodata.json index.html; do
    [[ -f "${staging}/${sub}/${meta}" ]] || continue
    cp -f "${staging}/${sub}/${meta}" "${subpath}/${meta}"
    chgrp "${PUBLISH_GROUP}" "${subpath}/${meta}" 2>/dev/null || true
    chmod g+rw,o+r "${subpath}/${meta}"
  done
  rm -rf "${staging}"
}

prepare_subdir() {
  local sub="$1"
  local subpath="${PUBLISH_DIR}/${sub}"
  [[ -d "${subpath}" ]] || return 0
  local name f
  for name in repodata.json repodata_from_packages.json current_repodata.json index.html; do
    f="${subpath}/${name}"
    if [[ -f "${f}" && ! -w "${f}" ]]; then
      echo "  removing non-writable ${f}"
      rm -f "${f}" || return 1
    fi
  done
  if [[ -d "${subpath}/.cache" ]]; then
    if ! rm -rf "${subpath}/.cache" 2>/dev/null; then
      echo "  note: cannot clear ${subpath}/.cache (owned by other user); staging index"
      return 2
    fi
  fi
  return 0
}

for sub in linux-64 noarch; do
  [[ -d "${PUBLISH_DIR}/${sub}" ]] || continue
  rc=0
  prepare_subdir "${sub}" || rc=$?
  if [[ "${rc}" -eq 1 ]]; then
    exit 1
  fi
  if [[ "${rc}" -eq 2 ]]; then
    index_subdir_in_staging "${sub}"
  else
    echo "  in-place index ${sub}"
    conda index --subdir "${sub}" "${PUBLISH_DIR}"
  fi
done

for sub in linux-64 noarch; do
  dest="${PUBLISH_DIR}/${sub}"
  [[ -d "${dest}" ]] || continue
  if [[ ! -f "${dest}/repodata.json" ]]; then
    echo "Missing ${dest}/repodata.json after conda index" >&2
    exit 1
  fi
  if ! grep -q 'boreal-plots-' "${dest}/repodata.json" 2>/dev/null; then
    if ls "${dest}"/boreal-plots-*.conda &>/dev/null; then
      echo "WARN: boreal-plots .conda present but not in ${sub}/repodata.json" >&2
    fi
  else
    echo "  ${sub}: boreal-plots listed in repodata"
  fi
  echo "  ${sub}/repodata.json ($(stat -c '%s' "${dest}/repodata.json") bytes)"
done

echo "Published packages to ${PUBLISH_DIR} as $(whoami)"
REMOTE

echo "OK: prod channel updated via ${SSH_TARGET} (${copied} package(s) pushed)"
echo "Verify: ls ${PUBLISH_DIR}/noarch/boreal-plots-*.conda"
echo "Next:   make test-publish"
