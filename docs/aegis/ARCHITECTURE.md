# AEGIS architecture (v0.4.0)

AEGIS is a single-user, offline desktop application written in Python 3 with a PySide6 (Qt 6) interface and a
local SQLite evidence store. It reuses the Phase 1–3 research library `rsalab` (in `SOURCE/rsalab`) unchanged.
About 5,000 lines of new Python sit in `aegis/`, with a 25-test pytest suite in `tests_aegis/`.

## Layers

```
 ┌──────────────────────── aegis/ui (PySide6) ──────────────────────────┐
 │ app.py: main window and navigation; pages.py: ten pages; common.py   │
 │ theme, tables, matplotlib canvas, QThread Worker                      │
 └───────────────▲───────────────────────────────▲──────────────────────┘
                 │ reads the Store on refresh   │ long jobs run in Worker threads
 ┌───────────────┴───────────┐ ┌────────────────┴───────────────────────┐
 │ aegis/discovery           │ │ aegis/research, aegis/gnfs              │
 │ certs.py  X.509 / PEM     │ │ siqs.py   SIQS (Contini)                │
 │ configs.py nginx, apache, │ │ lab.py    modulus checks, ECM/rho,      │
 │  haproxy, sshd, openssl   │ │           LLL/BKZ, smoothness, history  │
 │ inventory.py libs, mani-  │ │ gnfs/{poly,sieve,linalg,sqrt,driver}.py │
 │  fests; tls_probe.py      │ │ rsalab (Phase 1–3, unchanged)           │
 │ engine.py ingest/evaluate │ └────────────────┬───────────────────────┘
 └───────────────┬───────────┘                  │
 ┌───────────────┴──────────── aegis/analysis ──┴──────────────────────┐
 │ rules.py  findings with standards; kb.py standards + library facts   │
 │ graph.py  evidence-linked dependency graph, impact, blockers         │
 │ pqc.py    migration plan (Mosca, NIST IR 8547, NCSC phases)          │
 └───────────────┬─────────────────────────────────────────────────────┘
 ┌───────────────┴──────────── aegis/evidence ─────────────────────────┐
 │ export.py JSON / CSV / PDF;  cbom.py CycloneDX 1.6 CBOM              │
 │ integrity.py Ed25519-signed manifest of SHA-256 digests + LIMITS     │
 └───────────────┬─────────────────────────────────────────────────────┘
 ┌───────────────┴──────────── aegis/core ─────────────────────────────┐
 │ db.py Store: SQLite (WAL), hash-chained audit log; models.py enums  │
 │ paths.py per-user data directory (LOCALAPPDATA / XDG / AEGIS_HOME)   │
 └─────────────────────────────────────────────────────────────────────┘
```

## Data model (SQLite, `aegis/core/db.py`)

| Table | Purpose | Key fields |
|---|---|---|
| `audit_log` | Tamper-evident log of every state change | `seq, ts, actor, action, object, details, prev_hash, hash` with `hash = SHA-256(prev_hash ‖ canonical row)` |
| `authorisations` | Who authorised which scope | operator, free-text statement, canonical scope |
| `scans` | One collection run | authorisation id, scope, platform (hostname hashed), collector version, demo flag |
| `assets` | Inventory nodes | id prefix by kind (`CERT-`, `ALG-`, `SIG-`, `KEYF-`, `CFG-`, `PROTO-`, `LIB-`, `PKG-`, `APP-`, `EP-`, `HOST-`, `REF-`) |
| `evidence` | Raw observations | method, source, observation JSON, SHA-256 of the observation |
| `relationships` | Graph edges (dependant → dependency) | `rel_type`, `confidence` ∈ {confirmed, inferred, unknown}, `evidence_id`, `rationale` |
| `findings` | Weaknesses | ID `AEG-YYYY-NNNNN`, asset, rule, detection method, observation, evidence ids, timestamp, confidence, severity, standards, remediation, verification status, fingerprint |
| `experiments` | Research records | kind, params, `claim_type` ∈ {measured, theoretical, heuristic, unverified}, verified, wall time, peak memory, code version |
| `reports` | Exports | path, format, SHA-256, manifest path |

Every table that can hold synthetic rows has `is_demo`. The UI tags those rows `DEMO`, every page shows a badge when
demo rows exist, and exports carry `contains_demo_data` plus a PDF banner.

### Finding lifecycle
`open` → (`remediation_claimed` by an operator) → `verified_fixed` (set **only** by `engine.evaluate` when a re-scan
re-observes the asset and the rule no longer fires) or `retest_failed` (the condition is observed again after a claim
or a fix). `accepted_risk` and `false_positive` are operator decisions and are audit-logged with a note. A finding's
fingerprint is `SHA-256(asset | rule)`, so re-scans update rather than duplicate.

### Confidence on edges
* **confirmed**: verified by the collector, e.g. a certificate's signature verified against its issuer's public key
  (`verify_directly_issued_by`), a configuration directive pointing at a file that was parsed, or a TLS handshake
  completed at a protocol version.
* **inferred**: plausible but not checked, e.g. "nginx on this host normally links the system OpenSSL" (the binary's
  linkage was not inspected), or a subject/issuer name match without a signature check.
* **unknown**: a reference that could not be resolved (file missing or out of scope).

`graph.impact_of` computes the transitive dependants of a node and labels each with the *weakest* confidence on the
best path, so an inferred hop is never reported as confirmed.

## Trust boundaries
1. Inputs (files, configs, endpoints) are untrusted. Parsers are size-capped (`MAX_BYTES`), never execute content,
   and PEM private-key blocks are recorded by label and file permissions only; they are never decoded. PKCS#12/JKS
   containers are not opened.
2. The Store is trusted for availability only. The hash chain detects modification or deletion of audit rows
   inside the chain; it cannot stop someone with write access from rewriting the whole chain. Exporting the head hash
   (`aegis verify`) and keeping it elsewhere closes that gap.
3. Report signatures use an installation-local Ed25519 key (`<data_dir>/keys`, file mode 0600 on POSIX). A valid
   signature proves the files are unchanged since signing by the holder of that key. It does not prove the
   observations were true (see `integrity.LIMITS`, printed in every manifest and PDF).

## Concurrency
Long work (discovery, factoring, GNFS, exports) runs in `QThread` workers. The SQLite connection is opened with
`check_same_thread=False` and writes are serialised by an `RLock` inside `Store`. WAL mode lets the UI read while a
worker writes.

## Extension points
* New rule: add a function returning `_f(...)` findings in `analysis/rules.py` and dispatch it in `run_rules`.
* New collector: return observation dicts from a module in `discovery/` and map them to assets/edges in
  `engine.ingest` with an explicit confidence and an evidence record.
* New export: add a writer in `evidence/` and append the file to the list passed to `write_manifest`.

## Command line
`python -m aegis [--db PATH] [--actor NAME] {gui,discover,findings,plan,report,verify,demo,gnfs,research}`.
Without a sub-command the desktop application starts. See `USER_GUIDE.md`.
