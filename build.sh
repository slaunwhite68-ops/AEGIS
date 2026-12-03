#!/usr/bin/env bash
# AEGIS — one-step incremental Linux build.
# Put this file in the repository root (next to requirements.txt, aegis/, SOURCE/, packaging/) and run:
#     ./build.sh                 # build (or rebuild only what changed)
#     ./build.sh --run           # build, then start AEGIS
#     ./build.sh --help          # all options
#
# What it does, each step skipped when nothing relevant changed since the last successful build:
#   1. checks / installs system packages Qt needs (apt, dnf, zypper or pacman; uses sudo if not root)
#   2. finds Python 3.10-3.13 and creates .venv-build
#   3. installs Python dependencies (only when requirements.txt or the Python version changed)
#   4. runs the test suite (only when sources changed)
#   5. runs PyInstaller re-using its cache (only when sources, spec or dependencies changed)
#   6. writes dist/AEGIS-linux-x86_64.tar.gz and its SHA-256
# State is kept in .build/ ; delete it (or use --clean) to force a full rebuild.
set -Eeuo pipefail

# ------------------------------------------------------------------ options
CLEAN=0; SKIP_TESTS=0; SYSDEPS=1; RUN=0; NO_PACKAGE=0; FORCE=0; SLOW_TESTS=0; SECURITY=0
PY_REQ=""
usage() {
cat <<'EOF'
Usage: ./build.sh [options]
  --clean            delete .venv-build, .build, build/, dist/ and rebuild everything
  --force            rebuild the bundle even if nothing changed (keeps venv and caches)
  --skip-tests       do not run the test suite
  --slow-tests       also run slow tests (end-to-end GNFS, ~1 min)
  --security         also run security checks (bandit, pip-audit, CBOM schema, fuzz smoke)
  --no-system-deps   never call the system package manager
  --no-package       skip the .tar.gz archive
  --python PATH      use this Python interpreter
  --run              start AEGIS after a successful build
  -h, --help         show this help
Environment: PIP_INDEX_URL / PIP_EXTRA_INDEX_URL are honoured; SOURCE_DATE_EPOCH for reproducible archives.
EOF
}
while [[ $# -gt 0 ]]; do
  case "$1" in
    --clean) CLEAN=1 ;;
    --force) FORCE=1 ;;
    --skip-tests) SKIP_TESTS=1 ;;
    --slow-tests) SLOW_TESTS=1 ;;
    --security) SECURITY=1 ;;
    --no-system-deps) SYSDEPS=0 ;;
    --no-package) NO_PACKAGE=1 ;;
    --python) PY_REQ="${2:?--python needs a path}"; shift ;;
    --run) RUN=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1"; usage; exit 2 ;;
  esac
  shift
done

# ------------------------------------------------------------------ helpers
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
VENV="$ROOT/.venv-build"
STATE="$ROOT/.build"
DIST="$ROOT/dist"
WORK="$ROOT/build/pyinstaller"
LOG="$STATE/build.log"
if [[ -t 1 ]]; then B=$'\e[1m'; G=$'\e[32m'; Y=$'\e[33m'; R=$'\e[31m'; N=$'\e[0m'; else B=""; G=""; Y=""; R=""; N=""; fi
step() { echo "${B}==>${N} $*"; }
ok()   { echo "    ${G}✓${N} $*"; }
skip() { echo "    ${Y}↷${N} $*"; }
die()  { echo "${R}ERROR:${N} $*" >&2; exit 1; }
trap 'echo "${R}Build failed at line $LINENO.${N} Details: $LOG" >&2' ERR
# Keep pip and Python confined to our venv even if the user's shell redirects them elsewhere.
unset PIP_TARGET PIP_PREFIX PIP_USER PIP_REQUIRE_VIRTUALENV PYTHONHOME PYTHONPATH PYTHONUSERBASE VIRTUAL_ENV CONDA_PREFIX || true
export PIP_DISABLE_PIP_VERSION_CHECK=1

[[ -f requirements.txt && -d aegis && -f packaging/aegis.spec ]] || \
  die "run this from the AEGIS repository root (requirements.txt, aegis/, packaging/aegis.spec not found in $ROOT)"
[[ "$(uname -s)" == "Linux" ]] || die "this script is for Linux; on Windows use packaging\\build_windows.ps1"

if [[ $CLEAN -eq 1 ]]; then
  step "Cleaning previous build state"
  rm -rf "$VENV" "$STATE" "$ROOT/build" "$DIST"
  ok "removed .venv-build, .build, build/, dist/"
fi
mkdir -p "$STATE"
: > "$LOG"

# hash of a set of files/dirs (content + relative path), ignoring caches
tree_hash() {
  local p
  for p in "$@"; do
    [[ -e "$p" ]] || continue
    find "$p" -type f ! -path '*/__pycache__/*' ! -name '*.pyc' ! -path '*/.pytest_cache/*' -print0
  done | LC_ALL=C sort -z | xargs -0 -r sha256sum | sha256sum | cut -d' ' -f1
}
stamp_ok() { [[ -f "$STATE/$1" && "$(cat "$STATE/$1")" == "$2" ]]; }
stamp_set() { echo "$2" > "$STATE/$1"; }

# ------------------------------------------------------------------ 1. system packages
step "System packages for Qt"
SUDO=""
if [[ $EUID -ne 0 ]]; then command -v sudo >/dev/null && SUDO="sudo"; fi
missing=()
if command -v dpkg-query >/dev/null && command -v apt-get >/dev/null; then
  PM=apt
  for p in libegl1 libgl1 libxkbcommon0 libxkbcommon-x11-0 libdbus-1-3 libfontconfig1 libxcb-cursor0 \
           libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 libxcb-xinerama0 python3-venv; do
    dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q "install ok installed" || missing+=("$p")
  done
elif command -v dnf >/dev/null; then
  PM=dnf
  for p in mesa-libEGL mesa-libGL libxkbcommon libxkbcommon-x11 dbus-libs fontconfig xcb-util-cursor \
           xcb-util-wm xcb-util-keysyms; do rpm -q "$p" >/dev/null 2>&1 || missing+=("$p"); done
elif command -v zypper >/dev/null; then
  PM=zypper
  for p in libEGL1 libGL1 libxkbcommon0 libxkbcommon-x11-0 libdbus-1-3 fontconfig libxcb-cursor0; do
    rpm -q "$p" >/dev/null 2>&1 || missing+=("$p"); done
elif command -v pacman >/dev/null; then
  PM=pacman
  for p in libglvnd libxkbcommon libxkbcommon-x11 dbus fontconfig xcb-util-cursor xcb-util-wm xcb-util-keysyms; do
    pacman -Q "$p" >/dev/null 2>&1 || missing+=("$p"); done
else
  PM=none
fi
if [[ ${#missing[@]} -eq 0 ]]; then
  [[ $PM == none ]] && skip "unknown package manager; make sure Qt 6 runtime libraries (EGL, xkbcommon, xcb-cursor) are installed" \
                    || ok "all present ($PM)"
elif [[ $SYSDEPS -eq 0 ]]; then
  skip "missing (not installing, --no-system-deps): ${missing[*]}"
elif [[ $EUID -ne 0 && -z "$SUDO" ]]; then
  skip "missing and no sudo available: ${missing[*]} — install them as root, then re-run"
else
  echo "    installing: ${missing[*]}"
  case $PM in
    apt)    $SUDO apt-get update -qq >>"$LOG" 2>&1; $SUDO apt-get install -y -qq "${missing[@]}" >>"$LOG" 2>&1 ;;
    dnf)    $SUDO dnf install -y -q "${missing[@]}" >>"$LOG" 2>&1 ;;
    zypper) $SUDO zypper --non-interactive install "${missing[@]}" >>"$LOG" 2>&1 ;;
    pacman) $SUDO pacman -S --needed --noconfirm "${missing[@]}" >>"$LOG" 2>&1 ;;
  esac
  ok "installed"
fi

# ------------------------------------------------------------------ 2. Python + venv
step "Python interpreter"
pick_python() {
  if [[ -n "$PY_REQ" ]]; then echo "$PY_REQ"; return; fi
  local c
  for c in python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)' 2>/dev/null; then
      command -v "$c"; return
    fi
  done
}
PY="$(pick_python)"
[[ -n "$PY" ]] || die "Python 3.10-3.13 not found. Install one (e.g. 'sudo apt install python3.12 python3.12-venv') or pass --python PATH"
PYVER="$("$PY" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])')"
ok "$PY ($PYVER)"

if [[ -x "$VENV/bin/python" ]] && "$VENV/bin/python" -c 'import sys' 2>/dev/null \
   && [[ "$("$VENV/bin/python" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])')" == "$PYVER" ]]; then
  skip "virtual environment .venv-build up to date"
else
  rm -rf "$VENV"
  "$PY" -m venv "$VENV" >>"$LOG" 2>&1 || die "could not create a venv (on Debian/Ubuntu install python3-venv or python3.X-venv)"
  rm -f "$STATE/deps.hash"
  ok "created .venv-build"
fi
VPY="$VENV/bin/python"

# ------------------------------------------------------------------ 3. Python dependencies
step "Python dependencies"
DEPS_HASH="$( (cat requirements.txt; echo "$PYVER"; echo pyinstaller pytest) | sha256sum | cut -d' ' -f1)"
if stamp_ok deps.hash "$DEPS_HASH" && "$VPY" -c 'import PySide6, matplotlib, numpy, networkx, cryptography, reportlab, PyInstaller, pytest' 2>/dev/null; then
  skip "unchanged since last install"
else
  "$VPY" -m pip install --upgrade pip wheel >>"$LOG" 2>&1 || die "pip upgrade failed (network?) — see $LOG"
  "$VPY" -m pip install -r requirements.txt pyinstaller pytest >>"$LOG" 2>&1 || die "dependency install failed — see $LOG"
  "$VPY" -c 'import PySide6, matplotlib, numpy, networkx, cryptography, reportlab, PyInstaller, pytest' >>"$LOG" 2>&1 \
    || die "packages installed but cannot be imported from .venv-build — see $LOG"
  stamp_set deps.hash "$DEPS_HASH"
  rm -f "$STATE/bundle.hash"
  ok "installed (PySide6 $("$VPY" -c 'import PySide6; print(PySide6.__version__)' 2>/dev/null || echo '?'))"
fi

# ------------------------------------------------------------------ 4. tests
SRC_HASH="$(tree_hash aegis SOURCE/rsalab tests_aegis packaging requirements.txt)"
step "Tests"
if [[ $SKIP_TESTS -eq 1 ]]; then
  skip "skipped (--skip-tests)"
elif stamp_ok tests.hash "$SRC_HASH-$SLOW_TESTS" && [[ $FORCE -eq 0 ]]; then
  skip "sources unchanged since the last passing run"
else
  MARK=(-m "not slow"); [[ $SLOW_TESTS -eq 1 ]] && MARK=()
  if PYTHONPATH="$ROOT:$ROOT/SOURCE" QT_QPA_PLATFORM=offscreen AEGIS_HOME="$STATE/test-home" \
       "$VPY" -m pytest -q "${MARK[@]}" tests_aegis >>"$LOG" 2>&1; then
    stamp_set tests.hash "$SRC_HASH-$SLOW_TESTS"
    ok "$(grep -Eo '[0-9]+ passed[^=]*' "$LOG" | tail -1)"
  else
    tail -25 "$LOG"; die "tests failed — full output in $LOG (use --skip-tests to build anyway)"
  fi
fi

# ------------------------------------------------------------------ 4b. security checks (opt-in)
step "Security checks"
if [[ $SECURITY -eq 0 ]]; then
  skip "skipped (pass --security to run bandit, pip-audit, CBOM schema and a fuzz smoke)"
else
  "$VPY" -m pip install -q bandit pip-audit jsonschema referencing >>"$LOG" 2>&1 || skip "could not install dev tools"
  PYTHON="$VPY" bash tools/run_security_checks.sh || die "security checks reported findings — see output above and $LOG"
  ok "bandit, pip-audit, CBOM schema and fuzz smoke passed"
fi

# ------------------------------------------------------------------ 5. PyInstaller bundle
step "Application bundle (PyInstaller)"
BUNDLE_HASH="$SRC_HASH-$DEPS_HASH"
if [[ $FORCE -eq 0 ]] && stamp_ok bundle.hash "$BUNDLE_HASH" && [[ -x "$DIST/AEGIS/AEGIS" ]]; then
  skip "dist/AEGIS is up to date"
else
  export PYTHONHASHSEED=0
  export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-$(git log -1 --format=%ct 2>/dev/null || echo 1764720000)}"
  t0=$SECONDS
  # no --clean: PyInstaller re-uses its analysis cache in build/pyinstaller for unchanged modules
  "$VPY" -m PyInstaller --noconfirm --distpath "$DIST" --workpath "$WORK" packaging/aegis.spec >>"$LOG" 2>&1 \
    || { tail -25 "$LOG"; die "PyInstaller failed — see $LOG"; }
  AEGIS_HOME="$STATE/smoke-home" QT_QPA_PLATFORM=offscreen "$DIST/AEGIS/AEGIS" --version >>"$LOG" 2>&1 \
    || die "bundle smoke test failed — see $LOG"
  stamp_set bundle.hash "$BUNDLE_HASH"
  rm -f "$STATE/package.hash"
  ok "dist/AEGIS/AEGIS built in $((SECONDS - t0)) s ($(du -sh "$DIST/AEGIS" | cut -f1))"
fi

# ------------------------------------------------------------------ 6. archive
step "Release archive"
TARBALL="$DIST/AEGIS-linux-$(uname -m).tar.gz"
if [[ $NO_PACKAGE -eq 1 ]]; then
  skip "skipped (--no-package)"
elif stamp_ok package.hash "$BUNDLE_HASH" && [[ -f "$TARBALL" ]]; then
  skip "$(basename "$TARBALL") is up to date"
else
  EPOCH="${SOURCE_DATE_EPOCH:-1764720000}"
  tar --sort=name --mtime="@$EPOCH" --owner=0 --group=0 --numeric-owner -czf "$TARBALL" -C "$DIST" AEGIS
  (cd "$DIST" && sha256sum "$(basename "$TARBALL")" > "$(basename "$TARBALL").sha256")
  stamp_set package.hash "$BUNDLE_HASH"
  ok "$(basename "$TARBALL") ($(du -h "$TARBALL" | cut -f1)), sha256 $(cut -c1-16 "$TARBALL.sha256")…"
fi

trap - ERR
echo
echo "${G}${B}Build complete.${N}"
echo "  Run:      $DIST/AEGIS/AEGIS            (GUI)"
echo "            $DIST/AEGIS/AEGIS --help     (command line)"
echo "  From source without the bundle:  PYTHONPATH=$ROOT:$ROOT/SOURCE $VPY -m aegis"
echo "  Log:      $LOG"
if [[ $RUN -eq 1 ]]; then exec "$DIST/AEGIS/AEGIS"; fi
