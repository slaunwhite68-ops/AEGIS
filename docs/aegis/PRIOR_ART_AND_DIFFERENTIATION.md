# Prior art and commercial differentiation

Researched December 2026 from public vendor pages, project repositories and standards documents (sources at the
end). This is a desk review of **public material only**. We have not used any of these products, so we make no
claims about what they cannot do: "not found in public material" means exactly that. No customer research has
been done, and nothing here is evidence of demand.

## 1. What already exists

### Cryptographic inventory, posture management and PQC migration (commercial)
| Product | Publicly described capabilities (paraphrased) |
|---|---|
| **IBM Quantum Safe** (Explorer, Advisor, Remediator) | Explorer scans source and object code for cryptographic artefacts and dependencies and generates a CBOM. Advisor correlates CBOMs with network/endpoint scan data into an inventory and prioritises at-risk assets by policy. Remediator provides tested quantum-safe remediation patterns (TLS, VPN, cluster access). Executive "Portfolio View" dashboards. |
| **SandboxAQ AQtive Guard** | Filesystem, network and application analysers feeding one inventory; cross-references cryptographic use across them; vulnerability/compliance analysis; Discover and Protect modules; integrations with CrowdStrike Falcon and Palo Alto Networks; marketed for non-human-identity management too. Cloud-delivered option. |
| **Keyfactor AgileSec** (from the 2025 acquisition of InfoSec Global, plus CipherInsights) | Centralised, continuous cryptographic discovery across hosts, applications and network; policy/compliance dashboards; PQC-readiness tracking; ServiceNow and Tanium integrations; "AgileSec Agility" for changing cryptography without source changes. |
| **CyberArk (Venafi)** machine identity security | Certificate lifecycle management, PKI, code signing and SSH key management at scale. Discovery and context capabilities. TLS Protect and CodeSign Protect added support for NIST PQC algorithms (ML-DSA, SLH-DSA). |

### Open standards and open-source tooling
| Project | Relevance |
|---|---|
| **CycloneDX CBOM** (in CycloneDX 1.6, April 2024; Ecma TC54 / ECMA-424) | The open standard for describing cryptographic assets (algorithms, certificates, protocols, related material), their properties, their **dependencies** (`implements`/`uses`/`provides`) and evidence such as **occurrences**. AEGIS exports a partial CBOM rather than inventing a format. |
| **PQCA CBOMkit** (donated by IBM to the Linux Foundation's Post-Quantum Cryptography Alliance) | CBOMkit-hyperion / sonar-cryptography scans Java, Python and Go source for crypto calls. CBOMkit-theia scans container images and directories. Viewer and compliance checks. Apache-2.0. |
| **cdxgen** | Generates CycloneDX BOMs including CBOM with occurrence and call-stack evidence. |
| **sslyze, testssl.sh, Nmap ssl-enum-ciphers** | Mature TLS endpoint scanners, much deeper than the AEGIS probe. |

### Factoring software
| Project | Relevance |
|---|---|
| **CADO-NFS** (Inria; started about 2007) | Production NFS used for record computations such as RSA-704 (2012). Its authors put the CADO-NFS / msieve-QS crossover near 85 decimal digits. |
| **msieve, GGNFS** | Long-standing NFS and QS implementations; Franke–Kleinjung lattice sievers. |
| **YAFU** | Automated factoring with SIQS, ECM, SNFS and GNFS (via msieve), multi-threaded, with one of the fastest SIQS implementations. |

The AEGIS GNFS is **not new** and is not competitive with these tools. It is an instrumented, readable
implementation for teaching and for controlled comparisons.

## 2. Where AEGIS overlaps
Inventory, certificate/key/config discovery, algorithm risk findings, PQC-readiness prioritisation, dashboards and
reporting are all served by the products above, at much greater depth and scale. AEGIS does not compete on
coverage.

## 3. Candidate differentiators, stated carefully
The combination below is what AEGIS is built around. We found each element somewhere in public material, but we did
**not** find all of them described together in the material we reviewed. That does not mean no product has them.

1. **Per-edge evidence and confidence in the dependency graph.** Every relationship stores a confidence (confirmed,
   inferred or unknown), the evidence record behind it and a written rationale. Impact analysis propagates the
   weakest-link confidence. CBOM can express dependencies and occurrence evidence; we did not find a public
   description of a tool that grades confidence for each dependency edge.
2. **Remediation verified by re-observation.** `verified_fixed` can only be set by a re-scan that observes the asset
   again without the condition. Operator claims are recorded separately (`remediation_claimed`), and a recurrence
   becomes `retest_failed`. Vendors describe continuous monitoring, and that probably covers similar ground.
3. **Explicit epistemic labelling throughout.** Findings carry confidence. Research results carry
   measured/theoretical/heuristic/unverified labels. Reports carry a printed statement of what a signature does
   *not* prove.
4. **Offline, single-workstation, inspectable.** Python source, SQLite, no telemetry, no server. This is plausibly
   useful for air-gapped or small-team assessments, but we have no evidence of demand.
5. **Research laboratory in the same tool.** SIQS/GNFS/ECM/lattice experiments with claim labels. This is
   educational. It is not a security feature and does not inform RSA-2048 risk.

## 4. Honest positioning
* Credible today as an **open, auditable reference implementation / teaching tool** for evidence-linked
  cryptographic assessment, and as a **CBOM producer** for small estates.
* Not credible as an enterprise inventory platform: there are no agents, no fleet scale, no source-code analysis,
  no cloud KMS/HSM coverage, no ticketing integration and no support.
* Next steps if pursued: validate the CBOM export against the official schema and PQCA tools; import CBOMs from
  CBOMkit/cdxgen so AEGIS can add evidence-graded edges on top of them; user interviews before any commercial claim.

## Sources
* IBM: Quantum Safe Explorer product blog; IBM Research quantum-safe roadmap; IBM Quantum Safe Technology brochure;
  IBM Research blog "Managing cryptography with CBOMkit".
* SandboxAQ: AQtive Guard product pages and data sheet; CrowdStrike Marketplace listing.
* Keyfactor: AgileSec product page and documentation; Business Wire, 13 May 2025 (acquisition of InfoSec Global and
  CipherInsights).
* CyberArk: Venafi PQC capability press release (2 Oct 2024); CyberArk acquisition of Venafi completed 1 Oct 2024.
* CycloneDX: v1.6 release notes (OWASP, 9 Apr 2024); Authoritative Guide to CBOM; PQCA sonar-cryptography and cbomkit
  repositories; cdxgen release notes.
* CADO-NFS: P. Gaudry, CATREL workshop slides (2015); Bai, Thomé and Zimmermann, "Factorisation of RSA-704 with
  CADO-NFS", ePrint 2012/369. YAFU and msieve project pages.
