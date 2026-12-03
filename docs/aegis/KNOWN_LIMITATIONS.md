# Known limitations (AEGIS v0.4.0)

## Product status
* Research prototype. No certification, accreditation or government approval of any kind (see
  SECURITY_THREAT_MODEL.md §0). No customer has used it; nothing here is evidence of demand.
* **Windows build not produced in this environment.** The development container is Linux and cannot run the Windows
  PyInstaller toolchain. A tested PyInstaller spec, `packaging/build_windows.ps1` and a GitHub Actions job on
  `windows-2022` are provided, but no `AEGIS.exe` has been built or run by the developers. The Linux bundle was built
  and smoke-tested (CLI demo/report/verify/gnfs and GUI start-up, offscreen).
* Binaries are unsigned. No installer (MSI/DEB) yet: one-folder bundles only.
* The Windows certificate-store reader (`ssl.enum_certificates`) and Windows paths were written to the Python API but
  have **not been exercised on Windows**.

## Discovery
* Coverage: X.509 PEM/DER files, PEM private-key *labels*, PKCS#12/JKS *presence*, nginx, Apache httpd, HAProxy,
  OpenSSH `sshd_config`, `openssl.cnf`, a set of dependency manifests (requirements.txt, pyproject.toml,
  package.json, pom.xml, go.mod, Cargo.toml, .csproj), local OpenSSL/OpenSSH/Java versions, installed Python crypto
  packages, and optional TLS handshakes. Not covered: IIS/SChannel registry settings, Java keystores' contents,
  HSMs, cloud KMS, Kubernetes secrets, source-code call-site analysis (see PQCA sonar-cryptography for that),
  binary linkage inspection, SSH host keys on remote machines, IPsec/VPN configurations, S/MIME, code signing.
* Config parsers are line-based, not full grammars. `Include` directives are not followed. Defaults are those of
  current upstream releases; distribution-patched defaults may differ. Results from a parser are labelled with the
  parser used.
* `AEG-PQC-TLS` ("no hybrid PQ key exchange configured") is **inferred**: absence of a configured group does not
  prove the server cannot negotiate one (library defaults can enable X25519MLKEM768).
* Library → application edges ("nginx normally links the system OpenSSL") are **inferred**, not confirmed.
* The TLS probe uses the local Python `ssl` module. It can only test the protocol versions and ciphers that the
  local OpenSSL allows, so it may under-report legacy protocols the server still accepts.

## Analysis
* Rules are the developers' reading of NIST IR 8547 (final), SP 800-131A Rev. 2, SP 800-57, RFC 8996, SP 800-52
  Rev. 2, RFC 7465, CA/B Forum BRs and the NCSC PQC timelines. Library PQC/EOL facts in `analysis/kb.py` were checked
  against vendor pages listed there (status `V`) as of December 2026. They will go stale.
* The migration plan's priority uses Mosca's inequality with a **CRQC planning year that is an assumption** (default
  2035), plus data shelf-life and migration-time defaults that the operator should set. It is a planning aid, not a
  risk prediction.
* Severity levels are heuristic and not CVSS.

## Evidence and integrity
* The audit hash chain detects modification or deletion *within* the chain. A full rewrite by someone with write
  access is detectable only if the head hash was recorded elsewhere.
* The store is not encrypted at rest.
* Report signing uses a local software key. Verification without a trusted public key only proves internal
  consistency.
* **An intact signature does not prove an observation was truthful.** It proves the bytes are unchanged since
  signing.
* CBOM export (CycloneDX 1.6) is a partial mapping. Configurations, endpoints and applications are exported as
  non-crypto components; AEGIS edge confidence and evidence ids are kept as `properties`, not native CBOM fields.
  The output **is** now validated against the official CycloneDX 1.6 JSON schema (vendored under
  `schemas/cyclonedx-1.6/`, checked by `tools/validate_cbom.py` and `test_cbom_schema.py` in CI). Validity against
  the schema does not mean a CBOM tool will interpret the AEGIS-specific `properties` the way AEGIS does.
* Code signing: `packaging/sign_release.sh` can sign releases, but it needs the operator's own GPG key / Authenticode
  certificate. AEGIS ships no trusted signing key, and the published bundles here are unsigned.
* Fuzzing covers the three file parsers only; it is randomized by default (coverage-guided only when Atheris is
  installed) and has no persisted corpus. It is not a substitute for a penetration test.

## Research Laboratory and GNFS
* The GNFS is a teaching-scale, pure-Python/numpy implementation of a 1990s algorithm (not new). Measured range
  in this work: 64–104 bits (see GNFS_VS_SIQS.md). It is far slower than CADO-NFS or msieve and is not intended
  for production factoring. The polynomial is base-m (degree 3) without Kleinjung/Murphy optimisation. There is
  one large prime per side, no free relations, no cycle-finding for partial merges, and Gaussian elimination is
  dense bit-packed (block Lanczos is not implemented; scalar Wiedemann is, for comparison).
* The SIQS has no double-large-prime variation and no assembler sieve.
* At every size measured here, SIQS was faster than this GNFS. This matches the literature, which puts the QS/NFS
  crossover near 90–100 decimal digits for optimised implementations (around 300+ bits), far above the sizes run
  here.
* Nothing in AEGIS bears on the security of RSA-2048. The Phase-3 Schnorr-lattice construction was closed (Outcome
  C) and is not pursued further.

## UI
* Large estates (> ~5,000 assets) will make the graph view slow; the layout is a simple layered placement.
* Accessibility (screen-reader labels, high-contrast theme) has not been tested.
