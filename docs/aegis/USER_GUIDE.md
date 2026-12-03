# AEGIS user guide

AEGIS helps you build an evidence-backed inventory of an organisation's cryptography, see what depends on what,
plan a post-quantum migration, and produce reports whose integrity can be checked. It reads; it never changes the
systems it looks at, and it never reads private keys.

## First run
1. Start AEGIS (`python -m aegis`, or the `AEGIS` executable). The **Dashboard** is empty because nothing has been
   collected yet.
2. To explore with synthetic data, open **Cryptographic Estate → Load demonstration estate**. This generates
   "Example Ltd (DEMO)": a CA hierarchy, legacy RSA-1024 and expired certificates, weak nginx/Apache/HAProxy TLS
   settings, an `sshd_config` with SHA-1 algorithms, private-key files with loose permissions, and manifests that pin
   old crypto libraries. A red **DEMONSTRATION DATA PRESENT** badge appears on every page, and demo rows are tagged
   `DEMO`. Remove them with **Settings → Remove all demonstration data**.

## Collecting real data
**Cryptographic Estate → New discovery…**
* Enter your name and an **authorisation statement**: who approved the assessment, the reference and the scope.
  It is stored in the tamper-evident audit log before anything is read.
* List the paths to read (e.g. `/etc/ssl`, `/etc/nginx`, `C:\ProgramData\MyApp\certs`, a source checkout for
  manifests), and optionally `host:port` endpoints for TLS handshakes. **Only list systems you are authorised to
  assess.**
* Tick the confirmation and start. Collection runs in the background.

What is collected: certificate contents (public data), the *labels* and permissions of private-key files (never
their contents), the presence of key containers, TLS/SSH/OpenSSL configuration directives, library versions, manifest
dependencies, and handshake results.

CLI equivalent:
```bash
python -m aegis discover --authorisation "CR-1234 approved by J. Smith, build hosts" --path /etc/ssl --path /etc/nginx
```

## Pages
| Page | Use it to |
|---|---|
| **Dashboard** | See counts computed from the store: assets, open findings by severity, quantum-vulnerable uses, expiring certificates, re-scan-verified fixes, audit-chain status; the public-key algorithm mix; research records by claim type; the weaknesses with the largest blast radius. |
| **Cryptographic Estate** | Browse assets by kind; inspect attributes, findings, relationships (with confidence and rationale) and the raw evidence for each. |
| **Exposure and Migration** | Filter findings; read the observation, evidence, standards and remediation; record `remediation_claimed`, `accepted_risk` or `false_positive` with a note. The **PQC migration plan** tab ranks quantum-vulnerable uses P1–P3 by Mosca's inequality and graph impact, maps them to NCSC phases (2028/2031/2035) and NIST IR 8547 status, and lists blockers. Change the CRQC planning year to see how sensitive the plan is to that assumption. |
| **Dependency Graph** | Dependants are on the left and dependencies on the right. Solid edges are confirmed, dashed are inferred, dotted are unknown. Node colour shows the worst open finding. Click a node to see who depends on it, with path confidence. *Confirmed edges only* hides everything not verified by the collector. Hover an edge for its evidence id and rationale. |
| **Verification Lab** | Verify the audit chain; verify a report manifest; **re-scan** a previous scope to confirm remediation. A finding becomes `verified_fixed` only when the re-scan no longer observes the condition. A recurrence after a claim becomes `retest_failed`. |
| **Research Laboratory** | Bounded weak-key checks on a modulus; SIQS, GNFS, ECM or rho runs on freshly generated balanced test moduli; a small LLL vs BKZ control; a smoothness check; import of Phase 1–4 research records. Each record shows its claim type. |
| **GNFS Workbench** | Run the instrumented GNFS (line or lattice sieve; Gauss or Wiedemann) and see stage times. View the GNFS-vs-SIQS benchmark table and chart. |
| **Assurance Evidence** | Raw evidence with SHA-256, scans with their authorisation statements, and the audit log. |
| **Reports** | Export JSON, CSV (findings, migration plan), PDF and a CycloneDX 1.6 CBOM, plus an Ed25519-signed `manifest.json`. Verify any export. |
| **Settings** | Data paths, signing public key and fingerprint, operator name, demo-data removal, and the product status statement. |

## Reading results correctly
* **Confidence**: *confirmed* means the collector checked it; *inferred* means it is likely but not checked;
  *unknown* means the reference could not be resolved.
* **Quantum-vulnerable** does not mean broken. RSA and ECC are flagged because NIST IR 8547 deprecates them after
  2030 and disallows them after 2035, and the NCSC sets migration milestones. No cryptographically relevant quantum
  computer is known to exist.
* **Signed report**: the signature proves the files are unchanged since they were signed with this installation's
  key. It does not prove the observations were true or complete. To prove origin, give the verifier the expected
  public key (`aegis verify manifest.json --trusted-key key.pem`). The key is shown in Settings.
* **Research results** are on small test moduli and say nothing about RSA-2048.

## Command line
```
python -m aegis demo load|clear
python -m aegis findings
python -m aegis plan --crqc-year 2035
python -m aegis report [--out DIR] [--no-demo]
python -m aegis verify [manifest.json] [--trusted-key PEM]     # no argument: verify the audit chain
python -m aegis gnfs --bits 72 --sieve line|lattice --linalg gauss|wiedemann
python -m aegis research siqs|ecm|rho|analyse|smoothness|import-history [--bits N | --n N]
```
Global options: `--db PATH`, `--actor NAME`.
