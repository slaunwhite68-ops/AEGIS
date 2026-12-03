# AEGIS security architecture and threat model

**Status.** AEGIS v0.4.0 is a research prototype. It has **no** certification, accreditation, assurance mark or
government approval: no NCSC Assured Service, no CAPS, no Common Criteria evaluation, no FIPS 140 validation, no
Cyber Essentials for the product, and no independent penetration test. The NCSC mapping below is a self-assessment
written by the developers. It has not been reviewed by the NCSC or anyone else.

## 1. Assets
| Asset | Why it matters |
|---|---|
| Evidence store (`aegis.sqlite3`) | Holds the inventory of an organisation's cryptography: hostnames, certificate subjects, weak configurations. It is a map of weaknesses and is sensitive. |
| Report signing key (`keys/aegis_ed25519.pem`) | Anyone holding it can sign a fabricated report that will verify. |
| Exported reports | Sensitive for the same reason as the store. |
| Systems being assessed | Must not be changed or harmed by the assessment. |
| Private keys on those systems | Must never be read, copied or decoded. |

## 2. Actors
* **Operator**: authorised user running AEGIS on a workstation they control.
* **Report consumer**: an auditor or manager who receives exports.
* **Local attacker**: malware or another user on the workstation.
* **Malicious input author**: someone who controls a file or TLS endpoint inside the scan scope.
* **Insider**: an operator who wants a report to look better (or worse) than reality.

## 3. Threats and controls
| # | Threat (STRIDE) | Control in v0.4.0 | Residual risk |
|---|---|---|---|
| T1 | Information disclosure: AEGIS reads a private key | PEM `PRIVATE KEY` blocks are matched by label only and never decoded; containers (.p12/.pfx/.jks) are not opened; no password prompts exist. Test `test_private_keys_never_parsed_or_stored` checks that no key body appears in the store. | The scanner still *reads the file bytes* to find PEM labels. Run it with the least privilege that still sees the certificates you want. |
| T2 | Tampering with assessed systems | Collectors open files read-only; there is no write, restart or remediation code path. Test `test_scan_is_read_only` compares mtime, size and bytes before and after a scan. | TLS probing makes real connections, which appear in the target's logs. Probing runs only against endpoints listed explicitly. |
| T3 | Unauthorised scanning | Every scan requires an operator name and an authorisation statement (GUI: a confirmation tick box as well). Both are stored and hash-chained before collection starts. | AEGIS cannot check that the statement is true. |
| T4 | Malicious input (parser exploit, resource exhaustion) | Size caps per file, no evaluation of content, parsing by the `cryptography` library and simple regex/line parsers, per-file errors are caught and counted. | Bugs in `cryptography`/OpenSSL parsing remain possible. Keep dependencies patched (SBOM provided). |
| T5 | Tampering with stored evidence or audit history | SHA-256 hash chain over audit rows; per-evidence SHA-256; Verification Lab and `aegis verify` check the chain. | Whole-chain rewrite by someone with write access. Mitigation: record the head hash out of band. |
| T6 | Tampering with exported reports | Ed25519-signed manifest of SHA-256 digests; verification reports `MODIFIED` / `missing`. Verification against a trusted public key is supported (`--trusted-key`). | Without a trusted key, the embedded key only proves internal consistency, not origin. The tool says so. |
| T7 | Repudiation / insider fabrication | Operator name and authorisation recorded per scan; status changes are audit-logged with notes; `verified_fixed` can only be set by a re-scan, not by hand. | An insider can scan a cleaned copy rather than the real system. **A signature does not prove that an observation was truthful.** This limit is printed in every manifest and PDF. |
| T8 | Disclosure of the store or reports | Data stays local; no telemetry; no network use except explicit TLS probes. The hostname is stored only as a salted hash in scan metadata. | The store is not encrypted at rest. Use full-disk encryption and OS access control. Listed in KNOWN_LIMITATIONS. |
| T9 | Signing-key theft | Key file created with mode 0600 on POSIX. | On Windows the key relies on the user-profile ACL, and it is not hardware-protected. Future work: OS key store / HSM. |
| T10 | Supply-chain compromise of AEGIS | Pinned versions (`requirements-lock.txt`), CycloneDX SBOM (`tools/make_sbom.py`), CI builds from source, reproducibility settings (`SOURCE_DATE_EPOCH`, `PYTHONHASHSEED=0`). | Binaries are unsigned. The build has not been independently reproduced. |
| T11 | Misleading output (overclaiming) | Findings carry confidence; edges carry confidence and evidence; research records carry claim types; PQC findings say "migration required by published timelines", never "broken"; the Mosca horizon is labelled an assumption. Tests check the wording. | Rules encode the developers' reading of standards. That reading has not been independently checked. |

## 4. Secure development practices actually in place
* Automated tests (27) run in CI on Ubuntu and Windows (`.github/workflows/aegis-build.yml`).
* Static analysis (`bandit`) and dependency CVE audit (`pip-audit`) run in CI and via
  `tools/run_security_checks.sh`. At v0.4.1 bandit reports no medium-or-higher findings at medium+ confidence
  (every suppressed item carries a `# nosec` with a written justification), and pip-audit reports no known CVEs in
  the pinned dependencies.
* Parser fuzzing (`tools/fuzz_parsers.py`, Atheris-guided when available, otherwise randomized) runs as a CI smoke
  test and as a longer local run; a 20,000-iteration run found zero crashes (parsers fail closed on malformed input).
* CBOM exports are validated against the vendored official CycloneDX 1.6 JSON schema in CI
  (`tools/validate_cbom.py`, test `test_cbom_schema.py`).
* Release-signing tooling (`packaging/sign_release.sh`): GPG-signed `SHA256SUMS` for Linux artifacts and
  Authenticode via `osslsigncode` for the Windows executable, using the operator's own key/certificate.
* SBOM generation, pinned dependencies, and build scripts that run the tests before packaging.
* A vulnerability disclosure policy (`SECURITY.md`).
* Data minimisation: no private-key material; hostname hashed; no telemetry; demo data separated and removable.
* **Still requires outside humans (not done):** independent third-party code review, a professional penetration
  test, and a reproducible-build attestation by a second builder. The automated checks above are the inputs such a
  review would start from, not a substitute for it. Release binaries are signable but are not signed by any trusted
  authority, and there is no secure auto-update channel.

## 5. Mapping to UK guidance (self-assessment, informational only)
Mapped to the **Software Security Code of Practice** (DSIT/NCSC, published 7 May 2025; voluntary; 14 principles in
4 themes). The principle wording below is paraphrased; consult the Code itself.

| Theme / principle area | What AEGIS does | Gap |
|---|---|---|
| 1 Secure design and development: follow an established secure-development framework | Threat model (this file), tests in CI, documented architecture | No formal SSDLC framework (e.g. NIST SSDF) adoption evidence; no independent review |
| 1: understand the composition of the software and manage third-party risk | CycloneDX SBOM; pinned dependencies | No automated vulnerability scanning of dependencies in CI |
| 1: test before distribution | Unit, integration, GUI-smoke and CLI tests; bundle smoke test in CI | No fuzzing; no penetration test |
| 1: secure by design and default | Read-only collectors; no network by default; explicit authorisation; least data retained | Store not encrypted at rest |
| 2 Build environment security | CI with read-only token permissions; deterministic settings | Build provenance not signed (no SLSA attestation) |
| 3 Secure deployment and maintenance: distribute securely | SHA-256 of release archives printed by build scripts | Release binaries unsigned; no update mechanism |
| 3: vulnerability disclosure | `SECURITY.md` | No CVE numbering authority arrangement |
| 3: detect and manage vulnerabilities / provide timely updates | SBOM allows dependency tracking | No support period committed (prototype) |
| 4 Communication with customers: say what support you give | `KNOWN_LIMITATIONS.md`, this file | No support commitment; research prototype |

Other NCSC guidance used in design, not claimed as compliance:
* **NCSC PQC migration timelines** (2028 discovery and plan; 2031 priority migrations; 2035 complete). These drive
  the migration-plan phases.
* **NCSC guidance on cryptographic inventory and PQC preparation.** Discovery is treated as an ongoing activity,
  which is why re-scan verification exists.
* **NCSC Cyber Assessment Framework (CAF)** themes of asset management and logging. The inventory and audit log
  could support evidence for CAF outcomes, but AEGIS is not CAF-assured and does not produce CAF outcome ratings.

## 6. Independent testing plan
Automated, now in place (see §4): fuzzing of the three parsers, bandit static analysis, pip-audit dependency CVE
audit, and CBOM schema validation, all in CI.

Still requiring outside people (not done — a prototype cannot self-certify these):
1. Code review of `discovery/` parsers and `evidence/integrity.py` by a reviewer who did not write them.
2. Professional penetration test of the packaged Windows build (DLL search-order, file-permission, update-path).
3. Reproducible-build check: two independent builders compare bundle hashes (the build already sets
   `SOURCE_DATE_EPOCH` and `PYTHONHASHSEED=0` to make this possible).
4. Red-team exercise on report integrity: try to produce a verifying report with altered content, without the key.
5. Extended coverage-guided fuzzing (Atheris) with a persisted corpus, beyond the CI smoke test.
