#!/usr/bin/env bash
# Sign AEGIS release artifacts. AEGIS ships no trusted signing key of its own (it is a research prototype), so
# this uses YOUR key/certificate. It never generates a self-signed cert and calls it trusted.
#
#   Linux artifacts (.tar.gz):  GPG detached signatures + a signed SHA256SUMS file.
#   Windows executable (.exe):  Authenticode via osslsigncode, using a cert YOU supply.
#
# Usage:
#   packaging/sign_release.sh gpg  [--key KEYID] [dist/*.tar.gz ...]
#   packaging/sign_release.sh win  --pfx mycert.pfx [--pass PW] [--ts URL] dist/AEGIS/AEGIS.exe
#   packaging/sign_release.sh verify dist/SHA256SUMS            # verify sums + gpg signature
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST="$ROOT/dist"
die() { echo "ERROR: $*" >&2; exit 1; }
MODE="${1:-}"; shift || true

case "$MODE" in
gpg)
  command -v gpg >/dev/null || die "gpg not found (install gnupg)"
  KEY=""; FILES=()
  while [[ $# -gt 0 ]]; do case "$1" in --key) KEY="$2"; shift 2;; *) FILES+=("$1"); shift;; esac; done
  [[ ${#FILES[@]} -gt 0 ]] || FILES=("$DIST"/*.tar.gz)
  [[ -e "${FILES[0]}" ]] || die "no artifacts to sign (build first, or pass paths)"
  ( cd "$(dirname "${FILES[0]}")" && sha256sum "$(basename "${FILES[0]}")" $(for f in "${FILES[@]:1}"; do basename "$f"; done) > SHA256SUMS )
  SUMS="$(dirname "${FILES[0]}")/SHA256SUMS"
  GPGK=(); [[ -n "$KEY" ]] && GPGK=(--local-user "$KEY")
  gpg "${GPGK[@]}" --armor --detach-sign --output "$SUMS.asc" "$SUMS"
  for f in "${FILES[@]}"; do gpg "${GPGK[@]}" --armor --detach-sign --output "$f.asc" "$f"; done
  echo "Signed: $SUMS.asc and a .asc per artifact."
  echo "Verify: gpg --verify SHA256SUMS.asc SHA256SUMS && sha256sum -c SHA256SUMS"
  ;;
win)
  command -v osslsigncode >/dev/null || die "osslsigncode not found (install it to sign Windows exes from Linux)"
  PFX=""; PW=""; TS="http://timestamp.digicert.com"; EXE=""
  while [[ $# -gt 0 ]]; do case "$1" in
    --pfx) PFX="$2"; shift 2;; --pass) PW="$2"; shift 2;; --ts) TS="$2"; shift 2;; *) EXE="$1"; shift;; esac; done
  [[ -n "$PFX" && -f "$PFX" ]] || die "pass --pfx mycert.pfx (your Authenticode code-signing certificate)"
  [[ -n "$EXE" && -f "$EXE" ]] || die "pass the path to AEGIS.exe"
  osslsigncode sign -pkcs12 "$PFX" ${PW:+-pass "$PW"} -n "AEGIS" -i "https://example.invalid/aegis" \
    -ts "$TS" -in "$EXE" -out "$EXE.signed"
  mv "$EXE.signed" "$EXE"
  osslsigncode verify "$EXE" || true
  echo "Signed $EXE with $PFX."
  ;;
verify)
  SUMS="${1:-$DIST/SHA256SUMS}"
  [[ -f "$SUMS" ]] || die "no SHA256SUMS at $SUMS"
  [[ -f "$SUMS.asc" ]] && gpg --verify "$SUMS.asc" "$SUMS" || echo "note: no $SUMS.asc (hashes checked, signature not)"
  ( cd "$(dirname "$SUMS")" && sha256sum -c "$(basename "$SUMS")" )
  ;;
*)
  grep '^#' "$0" | sed 's/^# \?//'; exit 2 ;;
esac
