# Changelog

## 0.4.1 — 2026-12-03 (security hardening)
### Added
* `build.sh` — one-step incremental Linux build at the repository root (system deps, venv, deps, tests, PyInstaller
  bundle and archive; re-runs only what changed). `--security`, `--run`, `--clean`, `--skip-tests`, `--help`.
* CBOM schema validation: vendored official CycloneDX 1.6 schema (`schemas/cyclonedx-1.6/`), `tools/validate_cbom.py`
  and `test_cbom_schema.py`. The demo CBOM validates against the official schema.
* Parser fuzzing: `tools/fuzz_parsers.py` (Atheris-guided when available, else randomized) and a CI/`pytest` smoke
  test. A 20,000-iteration run found zero crashes.
* Static analysis and dependency audit: `bandit` and `pip-audit` wired into CI and `tools/run_security_checks.sh`.
  No medium+ bandit findings at medium+ confidence; no known CVEs in pinned dependencies. Intentional weak crypto in
  the demo generator and all internal SQL string-building are triaged with justified `# nosec` markers.
* Release signing: `packaging/sign_release.sh` (GPG `SHA256SUMS` for Linux, Authenticode via osslsigncode for
  Windows) using the operator's own key/certificate. `requirements-dev.txt` for the dev/CI toolchain.
### Changed
* CBOM export now prunes null/empty fields so it conforms to the CycloneDX schema.
* CI builds install `requirements-dev.txt` and run static analysis, dependency audit, CBOM validation and a fuzz
  smoke before packaging.
### Not done (needs outside humans)
* Independent code review, professional penetration test, reproducible-build attestation; published binaries remain
  unsigned. See `SECURITY_THREAT_MODEL.md` §4, §6.
* RSA-2048 is not broken and AEGIS makes no attempt to factor it; no factoring capability beyond the small verified
  research-scale runs was added or implied.

## 0.4.0 — 2026-12-03 (Phase 4, PROJECT AEGIS: first release)
### Added
* Desktop application (PySide6) with ten pages: Dashboard, Cryptographic Estate, Exposure and Migration,
  Dependency Graph, Verification Lab, Research Laboratory, GNFS Workbench, Assurance Evidence, Reports, Settings.
  Dark theme. Every figure is read from the store at display time, and demo data is badged and tagged.
* Evidence store (SQLite, WAL) with a SHA-256 hash-chained audit log, authorisation records per scan, evidence
  digests, and finding lifecycle states (open, remediation_claimed, verified_fixed, retest_failed, accepted_risk,
  false_positive).
* Read-only discovery: X.509 certificates (files, Windows stores), private-key labels and permissions only, key
  containers by presence, nginx/Apache/HAProxy/sshd/openssl.cnf parsers, library detection, manifest parsing
  (7 ecosystems), and an optional TLS probe of authorised endpoints.
* Rules mapped to NIST IR 8547, SP 800-131A r2, SP 800-57, RFC 8996, SP 800-52 r2, RFC 7465, CA/B BRs, OpenSSH/OpenSSL/
  JDK/Go PQC availability and the NCSC PQC timelines.
* Evidence-linked dependency graph (confirmed/inferred/unknown edges), weakest-link impact, migration blockers,
  layered visualisation.
* PQC migration planner (Mosca inequality with an explicit CRQC planning-year assumption; NCSC phase; NIST status).
* Exports: JSON, CSV, PDF, CycloneDX 1.6 CBOM. Ed25519-signed manifest with a printed limits statement.
  Verification against an embedded or trusted key.
* Research Laboratory: SIQS (new, Contini-style self-initialising QS), ECM/rho from rsalab, bounded modulus checks,
  LLL/BKZ control, a smoothness check, and import of the Phase 1–4 records with claim types.
* GNFS (new): base-m polynomial selection, rational/algebraic factor bases with quadratic characters, line and
  special-q lattice sieves, filtering (duplicates, singletons), GF(2) Gaussian elimination and scalar Wiedemann,
  exact algebraic square root. Benchmarked against SIQS (E4-A, E4-B).
* CLI (`python -m aegis …`), synthetic demonstration estate, pytest suite (25 tests), PyInstaller spec, Linux build
  script (built and smoke-tested), Windows build script and CI workflow (not executed here), SBOM generator,
  SECURITY.md, and documentation in `docs/aegis/`.

### Not changed
* `SOURCE/rsalab`, all Phase 1–3 documents, data and tests are unchanged. `CHECKPOINT.md` at the end of Phase 3 is
  preserved as `CHECKPOINT_PHASE3.md`.

### Known issues
See `KNOWN_LIMITATIONS.md`. Most significant: no Windows binary built in this environment; binaries unsigned;
store not encrypted at rest.
