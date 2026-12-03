#!/usr/bin/env bash
# Automated security checks a reviewer/pentester would start from. These do NOT replace an independent human
# review or a penetration test (see docs/aegis/SECURITY_THREAT_MODEL.md section 6); they are the repeatable,
# automatable part. Run from the repository root.
#   tools/run_security_checks.sh            # bandit (static analysis) + pip-audit (dependency CVEs) + fuzz smoke
# Each tool is skipped with a note if not installed. Dev tools: pip install bandit pip-audit jsonschema referencing
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"
PY="${PYTHON:-python3}"
rc=0
line() { printf '\n=== %s ===\n' "$1"; }

line "bandit — static analysis of aegis/ (security anti-patterns)"
if "$PY" -m bandit --version >/dev/null 2>&1; then
  "$PY" -m bandit -q -r aegis -x aegis/ui --severity-level medium --confidence-level medium || rc=1
else echo "skipped: pip install bandit"; fi

line "pip-audit — known CVEs in pinned dependencies"
if "$PY" -m pip_audit --version >/dev/null 2>&1; then
  "$PY" -m pip_audit -r requirements.txt || rc=1
else echo "skipped: pip install pip-audit"; fi

line "CBOM schema validation (CycloneDX 1.6)"
"$PY" tools/validate_cbom.py --demo || rc=1

line "parser fuzz smoke (5000 iterations)"
PYTHONPATH="$ROOT:$ROOT/SOURCE" "$PY" tools/fuzz_parsers.py 5000 || rc=1

line "result"
[[ $rc -eq 0 ]] && echo "all available checks passed" || echo "one or more checks reported findings (exit $rc)"
exit $rc
