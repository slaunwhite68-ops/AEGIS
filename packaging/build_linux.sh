#!/usr/bin/env bash
# Build AEGIS for Linux x86-64 (one-folder bundle). Run from the repository root.
set -euo pipefail
PY=${PYTHON:-python3}
$PY -m venv .venv-build
. .venv-build/bin/activate
pip install --upgrade pip
pip install -r requirements.txt pyinstaller pytest
export PYTHONPATH="$PWD:$PWD/SOURCE"
QT_QPA_PLATFORM=offscreen python -m pytest -q -m "not slow"
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-$(git log -1 --format=%ct 2>/dev/null || echo 1764720000)}
export PYTHONHASHSEED=0
pyinstaller --noconfirm --clean packaging/aegis.spec
tar --sort=name --mtime="@${SOURCE_DATE_EPOCH}" --owner=0 --group=0 --numeric-owner -czf dist/AEGIS-linux-x86_64.tar.gz -C dist AEGIS
sha256sum dist/AEGIS-linux-x86_64.tar.gz
