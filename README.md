# AEGIS

AEGIS is a desktop tool for finding out what cryptography an organisation actually runs, what depends on it, and what has to change before the post-quantum deadlines. It runs offline on Linux and Windows, keeps everything in a local SQLite file, and produces reports you can check for tampering.

It started as a research project into factoring RSA. That part ended with a clear negative result (RSA-2048 is not broken and nothing here gets anywhere near it), and the useful tooling that came out of it grew into AEGIS. The research is still in the repo and is still part of the app.

> Status: research prototype, version 0.4.1. It has no certification or government approval of any kind. Treat it as a tool you can read, run and check, not as an accredited product.

## What it does

**Finds your cryptography (read-only).** You point it at folders and, if you want, at TLS endpoints you're allowed to test. It reads:

- X.509 certificates (files, and the Windows certificate store)
- private key files, but only their type label and file permissions. It never opens or decodes a key.
- nginx, Apache, HAProxy, OpenSSH and OpenSSL config files
- the crypto libraries installed on the machine (OpenSSL, OpenSSH, Java, Python packages)
- dependency manifests (requirements.txt, package.json, pom.xml, go.mod, Cargo.toml, pyproject.toml, .csproj)

Before a scan starts you have to enter who authorised it. That statement goes into a hash-chained audit log, so it can't be quietly edited later. Nothing on the scanned system is changed.

**Turns what it finds into findings.** Each finding records the asset, how it was detected, what was seen, the evidence behind it, a confidence level, severity, the standard it relates to (NIST, NCSC, RFCs, CA/B Forum) and how to fix it. Examples: RSA-1024 keys, SHA-1 signatures, expired or long-lived certificates, TLS 1.0/1.1 still enabled, weak ciphers, key files readable by everyone, end-of-life OpenSSL.

**Shows what depends on what.** Everything goes into a dependency graph: applications, configs, certificates, keys, algorithms, libraries. Every link in the graph says *why* it exists and how sure we are about it: confirmed (actually checked, e.g. a certificate signature verified), inferred (likely but not checked) or unknown. Click any weak point and you see everything that depends on it.

**Plans the post-quantum migration.** RSA and elliptic-curve crypto are flagged for migration under NIST IR 8547 and the UK NCSC timeline (2028 / 2031 / 2035). They are *not* reported as broken. The plan ranks each item by data lifetime, migration effort and how much depends on it. The year a quantum computer might arrive is a setting you change, not a prediction.

**Checks that fixes really happened.** A finding only becomes "verified fixed" when a re-scan stops seeing the problem. Someone saying they fixed it isn't enough.

**Produces reports you can verify.** Exports to JSON, CSV, PDF and a CycloneDX 1.6 CBOM (cryptography bill of materials, validated against the official schema). Every export comes with an Ed25519-signed manifest of file hashes. Any change to a report file shows up when you verify it. A valid signature proves the files haven't changed since export. It does not prove the scan was honest or complete, and the reports say so.

**Research lab.** A self-initialising quadratic sieve (SIQS), a small instrumented General Number Field Sieve, ECM, Pollard rho and lattice-reduction experiments, all on freshly generated test numbers. Every result is labelled measured, theoretical, heuristic or unverified. The GNFS benchmark against SIQS is written up in `docs/aegis/GNFS_VS_SIQS.md` (short version: at 64–104 bits SIQS won every time). None of this has any bearing on real RSA keys.

## Screenshots

![Dashboard](docs/aegis/screenshots/01_dashboard.png)
![Dependency graph](docs/aegis/screenshots/04_dependency_graph.png)

All ten pages are in `docs/aegis/screenshots/`. The data shown is the built-in demo estate.

## Getting started

Linux, one command:

```bash
chmod +x build.sh
./build.sh --run
```

This installs what's missing, builds the app and starts it. Run it again later and it only rebuilds what changed. `./build.sh --help` lists the options.

From source on Linux or Windows (Python 3.10 to 3.13):

```bash
pip install -r requirements.txt
python -m aegis
```

To look around without scanning anything real: **Cryptographic Estate → Load demonstration estate**. Demo data is clearly marked on every page and can be removed in Settings.

Command line:

```bash
python -m aegis demo load
python -m aegis discover --authorisation "Approved by J. Smith, ticket CR-1234" --path /etc/ssl --path /etc/nginx
python -m aegis plan
python -m aegis report
python -m aegis verify path/to/manifest.json
```

A prebuilt Linux bundle is attached to the GitHub releases. Windows builds come from the CI workflow; I haven't produced one by hand.

## What's in the repo

| Path | Contents |
|---|---|
| `aegis/` | The application: discovery, rules, graph, migration planner, reports, research lab, GNFS, Qt interface |
| `tests_aegis/` | 27 automated tests (pytest) |
| `build.sh` | One-step incremental Linux build |
| `packaging/` | PyInstaller spec, Windows and Linux build scripts, release signing script |
| `tools/` | CBOM validator, parser fuzzer, security checks, SBOM generator, screenshot tool |
| `schemas/` | Official CycloneDX 1.6 JSON schema, used to validate CBOM exports |
| `docs/aegis/` | User guide, install guide, architecture, threat model, known limitations, GNFS vs SIQS report, prior art, changelog, screenshots |
| `SOURCE/rsalab/` | The factoring research library the app builds on |
| `SOURCE/experiments/` | Scripts behind every experiment, so results can be reproduced |
| `data/`, `figures/` | Raw experiment results and charts |
| `TESTS/` | Test suites from the earlier research phases |
| `*.md` in the root | The research write-ups from phases 1 to 3, including the negative results. `README_RESEARCH.md` is the original research readme. |
| `.github/workflows/` | CI: tests, static analysis, dependency audit, CBOM validation, fuzzing, builds for Linux and Windows |

## Security

The threat model is in `docs/aegis/SECURITY_THREAT_MODEL.md`. CI runs bandit, pip-audit, CBOM schema validation and a parser fuzz test on every push. Independent code review and a penetration test have not been done yet. To report a vulnerability, see `SECURITY.md`.

## Known limitations

The full list is in `docs/aegis/KNOWN_LIMITATIONS.md`. The main ones: the Windows build hasn't been run by hand, released binaries are unsigned, the database isn't encrypted at rest, and the GNFS is a teaching implementation, much slower than CADO-NFS or msieve.

## License and credit

Copyright © 2026 Sarah Lynne (slaunwhite68@gmail.com).

Licensed under the Apache License 2.0 (see `LICENSE`). You can use, change and redistribute the code, including commercially, **as long as you credit the author**: keep the copyright notice and the `NOTICE` file, and say what you changed. Removing the credit is a breach of the licence.

If you use AEGIS or its research results in a paper or project, please cite it (see `CITATION.cff`).
