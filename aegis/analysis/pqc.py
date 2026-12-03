"""Post-quantum exposure and migration planning.

Inputs: stored assets, findings and the dependency graph. Output: an ordered plan whose every item states
the observation, the governing guidance (NIST IR 8547 dates, NCSC milestones), the PQC target, the blockers
found in the graph, and a priority with the reasoning behind it.

Priority uses Mosca's inequality as a planning heuristic: if (data shelf-life x) + (migration time y) exceeds
the time until a cryptographically relevant quantum computer (z), confidentiality is exposed today to
harvest-now-decrypt-later. z is NOT known; the default (2035, the NCSC/NIST completion date) is a planning
assumption the user can change in Settings, never a prediction.
"""
import json
from datetime import date

from .graph import build_graph, impact_of

QV_FAMILIES = {"RSA", "ECDSA", "EdDSA", "DSA", "DH"}
TARGET = {"signature": "ML-DSA-65 (FIPS 204); SLH-DSA (FIPS 205) where conservative assumptions are needed; "
                       "LMS/XMSS (SP 800-208) for firmware signing",
          "key_establishment": "Hybrid X25519MLKEM768 now, ML-KEM-768 (FIPS 203) as default parameter set"}
DEFAULT_SHELF_LIFE = {"tls_config": 5, "tls_endpoint": 5, "ssh_config": 3, "certificate": 1, "library": 0,
                      "package": 0, "application": 5}
DEFAULT_MIGRATION_YEARS = {"tls_config": 2, "tls_endpoint": 2, "ssh_config": 1, "certificate": 1, "library": 2,
                           "package": 2, "application": 3}


def ncsc_phase(priority):
    return {"P1": "2028-2031: early, highest-priority migration (NCSC)",
            "P2": "by 2031: refine roadmap; migrate with platform refresh (NCSC)",
            "P3": "by 2035: complete migration (NCSC, NIST IR 8547 disallowance after 2035)"}[priority]


def plan(store, crqc_year=2035, today=None, include_demo=True):
    today = today or date.today()
    z = max(0, crqc_year - today.year)
    G = build_graph(store, include_demo)
    items = []
    assets = {a["id"]: a for a in store.query("SELECT * FROM assets")}
    for f in store.query("SELECT * FROM findings WHERE rule_id LIKE 'AEG-PQC-%' AND verification NOT IN "  # nosec B608 - fixed query text; the appended clause is a constant
                         "('verified_fixed','false_positive')" + ("" if include_demo else " AND is_demo=0")):
        a = assets.get(f["asset_id"])
        if not a:
            continue
        attrs = json.loads(a["attributes"] or "{}")
        kind = a["kind"]
        usage = "key_establishment" if kind in ("tls_config", "ssh_config", "tls_endpoint") or f["rule_id"] in ("AEG-PQC-TLS", "AEG-PQC-SSH") else "signature"
        x = attrs.get("data_shelf_life_years", DEFAULT_SHELF_LIFE.get(kind, 2))
        y = DEFAULT_MIGRATION_YEARS.get(kind, 2)
        dependants = impact_of(G, a["id"]) if a["id"] in G else {}
        apps = [G.nodes[d]["name"] for d in dependants if G.nodes[d]["kind"] == "application"]
        blockers = []
        for dep in (G.successors(a["id"]) if a["id"] in G else []):
            for g in G.nodes[dep]["findings"]:
                if g["rule_id"] == "AEG-PQC-LIB":
                    blockers.append(G.nodes[dep]["name"])
        for d2 in dependants:
            pass
        mosca = usage == "key_establishment" and x + y > z
        if mosca:
            pr, why = "P1", f"Mosca: shelf-life {x}y + migration {y}y > {z}y to the {crqc_year} planning horizon (harvest-now-decrypt-later exposure)"
        elif usage == "signature" and attrs.get("not_after", "") > "2031":
            pr, why = "P2", "signature key valid beyond 2030 (NIST IR 8547 deprecation)"
        elif len(dependants) >= 3:
            pr, why = "P2", f"{len(dependants)} dependants in the graph"
        else:
            pr, why = "P3", "no time-critical driver found"
        items.append(dict(finding=f["id"], asset=a["id"], asset_name=a["name"], kind=kind, usage=usage,
                          observation=f["observation"], priority=pr, rationale=why, ncsc_phase=ncsc_phase(pr),
                          nist_status="deprecated after 2030, disallowed after 2035 (NIST IR 8547)",
                          target=TARGET[usage], blockers=sorted(set(blockers)), dependant_count=len(dependants),
                          dependant_applications=apps[:10], is_demo=bool(a["is_demo"]),
                          assumption=f"CRQC planning year {crqc_year} (assumption, not a prediction)"))
    items.sort(key=lambda r: (r["priority"], -r["dependant_count"]))
    summary = dict(total=len(items), P1=sum(r["priority"] == "P1" for r in items),
                   P2=sum(r["priority"] == "P2" for r in items), P3=sum(r["priority"] == "P3" for r in items),
                   blocked=sum(1 for r in items if r["blockers"]), crqc_planning_year=crqc_year)
    return items, summary


def readiness(store, include_demo=True):
    """Share of discovered public-key usages that already have a PQC or hybrid option configured/available.
    Reported as counts, not a score, so it cannot overstate precision."""
    q = "" if include_demo else " AND is_demo=0"
    qv = store.scalar("SELECT COUNT(*) FROM findings WHERE rule_id LIKE 'AEG-PQC-%' AND verification NOT IN ('verified_fixed','false_positive')" + q) or 0  # nosec B608 - interpolated part is a hardcoded constant (table name or `is_demo` filter), never user input
    fixed = store.scalar("SELECT COUNT(*) FROM findings WHERE rule_id LIKE 'AEG-PQC-%' AND verification='verified_fixed'" + q) or 0  # nosec B608 - interpolated part is a hardcoded constant (table name or `is_demo` filter), never user input
    return dict(quantum_vulnerable_open=qv, migrated_verified=fixed)
