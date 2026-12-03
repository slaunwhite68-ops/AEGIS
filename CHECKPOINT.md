# CHECKPOINT: end of Phase 4 / PROJECT AEGIS v0.4.1 (2026-12-03)

Earlier checkpoints are preserved unchanged: `CHECKPOINT_PHASE3.md` (end of Phase 3) and `CHECKPOINT_PHASE2.md`.

## State
* AEGIS v0.4.0 is implemented and working on Linux: desktop GUI (10 pages), CLI, discovery, rules, dependency graph,
  PQC planner, exports (JSON/CSV/PDF/CBOM) with signed manifests, Research Laboratory, and GNFS Workbench.
* Tests: `tests_aegis/`, 27 pytest tests, all passing (adds CBOM-schema and parser-fuzz smoke). The Phase 1–3 suites were re-run unchanged: `TESTS/test_phase3.py`
  50/50 checks, `TESTS/run_all.py` 36 tests with 0 must-succeed failures. Their regenerated result files were moved to
  `data/phase4/rerun_phase1_3_tests/`, and the original `TESTS/results/*` files were restored byte-for-byte from the
  Phase-3 archive.
* Every Phase 1–3 file is byte-identical to the Phase-3 archive except the old `README.md`, which now lives at
  `README_RESEARCH.md` (Phase-4 section prepended, earlier text kept below it). `README.md` is the new GitHub readme.
* Linux bundle built with PyInstaller and smoke-tested (CLI and GUI start-up). **Windows executable not built**
  (Linux-only build environment). Build script and CI job provided.
* No factoring claim beyond the verified small-modulus runs listed below. **RSA-2048 is not broken; nothing here
  suggests otherwise.**

## Phase-4 experiments
| Exp | Script | Data | Result |
|---|---|---|---|
| E4-A | SOURCE/experiments/exp_gnfs_vs_siqs.py | data/phase4/gnfs_vs_siqs.csv, _summary.csv | SIQS faster on all 12 moduli (64–104 b); GNFS-line 11/12 (one 104-b timeout at 3,600 s); lattice 8/8 but 3–13× slower than line |
| E4-B | exp_gnfs_linalg.py | data/phase4/gnfs_linalg.csv | Gauss 0.3–1.0 s vs scalar Wiedemann ≈ 600 s (time-boxed); both found factors |
| E4-C | exp_siqs_extension.py | data/phase4/siqs_extension.csv | SIQS 112–160 b, 1 key each, 2.7–248 s, all verified |
Figure: `figures/phase4_gnfs_vs_siqs.png`. Report: `docs/aegis/GNFS_VS_SIQS.md`.

## Milestones
1. Core, store, audit chain, discovery, rules, demo estate: **done**.
2. Graph, PQC planner, exports, integrity: **done** (CBOM export added).
3. Research Laboratory, SIQS, GNFS, benchmarks: **done**.
4. UI, tests, packaging, documentation: **done**, except the Windows binary (blocker below).

## Blockers and open items
* Windows `.exe`: needs a Windows machine or the provided GitHub Actions workflow.
* Release signing tooling added (packaging/sign_release.sh); binaries here remain unsigned (no trusted key).
* CBOM export now validated against the vendored official CycloneDX 1.6 schema in CI.
* GNFS per-modulus variance (over 100× at 104 bits) is unexplained. Proper polynomial selection is future work.
* Parser fuzzing, bandit static analysis and pip-audit are in CI. Independent review and penetration testing still need outside humans (SECURITY_THREAT_MODEL.md §6).

## Where things are
`aegis/` source · `tests_aegis/` tests · `packaging/` build · `.github/workflows/` CI · `tools/` screenshots,
SBOM and release ZIP · `docs/aegis/` all Phase-4 documents and screenshots · `SECURITY.md` disclosure policy · `build.sh` one-step build · `schemas/` vendored CycloneDX ·
`requirements*.txt` · `sbom.cdx.json`.
