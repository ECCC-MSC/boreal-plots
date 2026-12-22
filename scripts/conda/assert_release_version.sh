#!/usr/bin/env bash
# Refuse prod publish when the built version is a hatch-vcs / .dev build.
# Prefer the conda artifact version (what we upload) over a dirty-tree hatch version.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "${ROOT}"

version=""

# Built package: boreal-plots-<version>-*.conda / .tar.bz2 (noarch)
shopt -s nullglob
for pkg in build/channel/noarch/boreal-plots-*.conda build/channel/noarch/boreal-plots-*.tar.bz2 \
  build/channel/linux-64/boreal-plots-*.conda build/channel/linux-64/boreal-plots-*.tar.bz2; do
  base="$(basename "${pkg}")"
  # boreal-plots-2026.10.0-py_0.conda
  version="${base#boreal-plots-}"
  version="${version%%-py*}"
  break
done
shopt -u nullglob

if [[ -z "${version}" ]] && command -v pixi >/dev/null 2>&1 && [[ -f pyproject.toml ]]; then
  version="$(pixi run -e packaging hatch version 2>/dev/null | tail -n1 | tr -d '[:space:]')"
fi
if [[ -z "${version}" ]]; then
  version="$(python3 -c "from importlib.metadata import version; print(version('boreal-plots'))" 2>/dev/null || true)"
fi
if [[ -z "${version}" ]]; then
  version="$(python3 -c "import boreal.plots; print(boreal.plots.__version__)" 2>/dev/null || true)"
fi
if [[ -z "${version}" ]]; then
  echo "assert_release_version: could not determine package version" >&2
  exit 1
fi

if [[ "${version}" == *".dev"* ]]; then
  echo "assert_release_version: refusing publish for dev version '${version}'" >&2
  exit 1
fi

echo "assert_release_version: ok (${version})"
