"""Discovery orchestration: authorisation -> collectors -> assets/evidence/relationships -> rules -> findings
-> re-verification of earlier findings.

Nothing here writes outside the AEGIS data directory. The authorisation record (operator, statement, scope)
is stored and audited before any collector runs; collectors only read paths / endpoints inside that scope.
"""
import json
import os

from .. import __version__
from ..core.db import sha256, canon
from ..core.models import Confidence
from ..core.paths import platform_info
from ..analysis.rules import run_rules
from . import certs as C
from . import configs as G
from . import inventory as I


def _cert_asset_id(c):
    return "CERT-" + c["sha256_fingerprint"][:16]


def _alg_node(pk):
    return "ALG-" + (pk.get("detail") or pk.get("algorithm") or "unknown").replace(" ", "_")


def ingest(store, sid, obs, is_demo=False):
    """Store one batch of collector observations. Returns counters."""
    V = f"aegis-{__version__}"
    cnt = dict(assets=0, evidence=0, relationships=0)
    host_id = "HOST-" + platform_info()["node_hash"]
    store.upsert_asset(host_id, "host", obs.get("host_label", "this host"), dict(platform=platform_info()), sid, is_demo)
    cert_by_path = {}
    cert_objs = {}

    _add_ev = store.add_evidence

    def _ev(*a, **k):
        cnt["evidence"] += 1
        return _add_ev(*a, **k)
    store.add_evidence = _ev

    def rel(src, dst, t, conf, ev, why):
        store.add_relationship(src, dst, t, conf, ev, why, sid, is_demo)
        cnt["relationships"] += 1

    for c in obs.get("certificates", []):
        if c.get("kind") != "certificate":
            continue
        ev = store.add_evidence(sid, "x509-parse", c["source"], c, V, is_demo)
        aid = _cert_asset_id(c)
        attrs = dict(c, evidence_ids=[ev])
        store.upsert_asset(aid, "certificate", c["subject"][:120] or c["sha256_fingerprint"][:16], attrs, sid, is_demo)
        cnt["assets"] += 1
        cert_by_path.setdefault(os.path.abspath(c["source"]) if not c["source"].startswith(("winstore:", "tls://")) else c["source"], []).append(aid)
        cert_objs[aid] = c
        alg = _alg_node(c["public_key"])
        store.upsert_asset(alg, "algorithm", c["public_key"].get("detail"), dict(family=c["public_key"].get("algorithm"),
                           key_bits=c["public_key"].get("key_bits")), sid, is_demo)
        rel(aid, alg, "uses_public_key_algorithm", Confidence.CONFIRMED.value, ev, "parsed SubjectPublicKeyInfo")
        sig = "SIG-" + str(c.get("signature_algorithm"))
        store.upsert_asset(sig, "algorithm", c.get("signature_algorithm"), dict(family="signature", hash=c.get("signature_hash")), sid, is_demo)
        rel(aid, sig, "signed_with", Confidence.CONFIRMED.value, ev, "parsed signatureAlgorithm")
        rel(host_id, aid, "stores_certificate", Confidence.CONFIRMED.value, ev, f"found at {c['source']}")
    # issuer links: confirmed when the issuer key verifies the signature, inferred on name match only
    by_subject = {}
    for aid, c in cert_objs.items():
        by_subject.setdefault(c["subject"], []).append(aid)
    for aid, c in cert_objs.items():
        if c.get("self_signed"):
            continue
        for pid in by_subject.get(c["issuer"], []):
            if pid == aid:
                continue
            conf, why = Confidence.INFERRED.value, "issuer DN equals subject DN (signature not checked)"
            try:
                child = C.load_cert(c["source"]) if not c["source"].startswith(("winstore", "tls://")) else []
                parent = C.load_cert(cert_objs[pid]["source"]) if not cert_objs[pid]["source"].startswith(("winstore", "tls://")) else []
                ch = [x for x in child if x.fingerprint(C.hashes.SHA256()).hex() == c["sha256_fingerprint"]]
                pa = [x for x in parent if x.fingerprint(C.hashes.SHA256()).hex() == cert_objs[pid]["sha256_fingerprint"]]
                if ch and pa and C.issued_by(ch[0], pa[0]):
                    conf, why = Confidence.CONFIRMED.value, "issuer public key verifies the certificate signature"
            except Exception:
                pass
            ev = store.add_evidence(sid, "issuer-link", c["source"], dict(child=aid, parent=pid, basis=why), V, is_demo)
            rel(aid, pid, "issued_by", conf, ev, why)
    for k in obs.get("keyfiles", []):
        ev = store.add_evidence(sid, "pem-label-only", k["source"], k, V, is_demo)
        aid = "KEYF-" + sha256(os.path.abspath(k["source"]))[:16]
        store.upsert_asset(aid, k["kind"], os.path.basename(k["source"]), dict(k, evidence_ids=[ev]), sid, is_demo)
        cnt["assets"] += 1
        rel(host_id, aid, "stores_private_key_material", Confidence.CONFIRMED.value, ev, "PEM label / container file observed")
    for cf in obs.get("configs", []):
        ev = store.add_evidence(sid, "config-parse", cf["source"], cf, V, is_demo)
        aid = "CFG-" + sha256(os.path.abspath(cf["source"]) + str(cf.get("block", 0)))[:16]
        if cf.get("dhparam") and os.path.exists(cf["dhparam"]):
            cf["dh_bits"] = _dh_bits(cf["dhparam"])
        label = f"{cf.get('product')}: {os.path.basename(cf['source'])}" + (f" [{', '.join(cf.get('names') or [])}]" if cf.get("names") else "")
        store.upsert_asset(aid, cf["kind"], label, dict(cf, evidence_ids=[ev]), sid, is_demo)
        cnt["assets"] += 1
        rel(host_id, aid, "has_configuration", Confidence.CONFIRMED.value, ev, "file parsed")
        for p in cf.get("protocols") or []:
            pid = "PROTO-" + p
            store.upsert_asset(pid, "protocol", p, dict(), sid, is_demo)
            rel(aid, pid, "enables_protocol", Confidence.CONFIRMED.value, ev, "explicit protocol directive")
        for ref in cf.get("cert_refs") or []:
            path = ref if os.path.isabs(ref) else os.path.join(os.path.dirname(cf["source"]), ref)
            tgt = cert_by_path.get(os.path.abspath(path))
            if tgt:
                for t in tgt:
                    rel(aid, t, "uses_certificate", Confidence.CONFIRMED.value, ev, f"directive references {ref}; file parsed")
            else:
                mid = "REF-" + sha256(path)[:16]
                store.upsert_asset(mid, "unresolved_reference", ref, dict(path=path, exists=os.path.exists(path)), sid, is_demo)
                rel(aid, mid, "uses_certificate", Confidence.UNKNOWN.value, ev, "referenced file not parsed / not found in scope")
        for ref in cf.get("key_refs") or []:
            path = ref if os.path.isabs(ref) else os.path.join(os.path.dirname(cf["source"]), ref)
            kid = "KEYF-" + sha256(os.path.abspath(path))[:16]
            exists = store.scalar("SELECT 1 FROM assets WHERE id=?", (kid,))
            rel(aid, kid if exists else "REF-" + sha256(path)[:16], "uses_private_key", Confidence.CONFIRMED.value if exists
                else Confidence.UNKNOWN.value, ev, f"directive references {ref}")
        if cf.get("names"):
            app = "APP-" + sha256(",".join(sorted(cf["names"])))[:12]
            store.upsert_asset(app, "application", " ".join(cf["names"])[:80], dict(server_names=cf["names"]), sid, is_demo)
            rel(app, aid, "served_by_configuration", Confidence.INFERRED.value, ev, "server_name directive in this block")
    for lib in obs.get("libraries", []):
        ev = store.add_evidence(sid, "library-detect", lib.get("location") or lib["name"], lib, V, is_demo)
        aid = "LIB-" + sha256(lib["name"] + str(lib.get("version")) + str(lib.get("location")))[:16]
        store.upsert_asset(aid, "library", f"{lib['name']} {lib.get('version') or lib.get('soname_version') or ''}".strip(),
                           dict(lib, evidence_ids=[ev]), sid, is_demo)
        cnt["assets"] += 1
        rel(host_id, aid, "has_library", Confidence.CONFIRMED.value, ev, lib.get("method", ""))
        if lib["name"] in ("openssl", "openssh"):
            for cfa in store.query("SELECT id, attributes FROM assets WHERE kind IN ('tls_config','ssh_config') AND scan_id=?", (sid,)):
                prod = json.loads(cfa["attributes"]).get("product")
                if (lib["name"] == "openssl" and prod in ("nginx", "apache", "haproxy", "openssl.cnf")) or \
                   (lib["name"] == "openssh" and prod == "openssh"):
                    rel(cfa["id"], aid, "likely_uses_library", Confidence.INFERRED.value, ev,
                        f"{prod} on this host normally links the system {lib['name']}; linkage not inspected")
    for man in obs.get("manifests", []):
        ev = store.add_evidence(sid, "manifest-parse", man["source"], man, V, is_demo)
        app = "APP-" + sha256(os.path.abspath(man["source"]))[:12]
        store.upsert_asset(app, "application", man["project"], dict(manifest=man["source"], ecosystem=man["ecosystem"],
                           evidence_ids=[ev]), sid, is_demo)
        cnt["assets"] += 1
        for d in man["dependencies"]:
            if not d.get("crypto"):
                continue
            pid = f"PKG-{d['ecosystem']}:{d['name']}@{d.get('version') or '?'}"
            store.upsert_asset(pid, "package", f"{d['name']} {d.get('version') or ''}".strip(),
                               dict(d, evidence_ids=[ev], name=d["name"], version=d.get("version")), sid, is_demo)
            rel(app, pid, "depends_on", Confidence.CONFIRMED.value, ev, f"declared in {os.path.basename(man['source'])}")
    for ep in obs.get("endpoints", []):
        ev = store.add_evidence(sid, "tls-handshake", f"{ep['host']}:{ep['port']}", ep, V, is_demo)
        aid = f"EP-{ep['host']}:{ep['port']}"
        store.upsert_asset(aid, "tls_endpoint", f"{ep['host']}:{ep['port']}", dict(ep, evidence_ids=[ev],
                           protocols=ep.get("accepted", [])), sid, is_demo)
        cnt["assets"] += 1
        if ep.get("certificate"):
            c = ep["certificate"]
            cid = _cert_asset_id(c)
            ev2 = store.add_evidence(sid, "x509-parse", c["source"], c, V, is_demo)
            store.upsert_asset(cid, "certificate", c["subject"][:120], dict(c, evidence_ids=[ev2]), sid, is_demo)
            rel(aid, cid, "presents_certificate", Confidence.CONFIRMED.value, ev, "certificate presented in handshake")
        for p in ep.get("accepted", []):
            store.upsert_asset("PROTO-" + p, "protocol", p, dict(), sid, is_demo)
            rel(aid, "PROTO-" + p, "accepts_protocol", Confidence.CONFIRMED.value, ev, "handshake completed at this version")
    store.add_evidence = _add_ev
    return cnt


def _dh_bits(path):
    try:
        from cryptography.hazmat.primitives.serialization import load_pem_parameters
        with open(path, "rb") as fh:
            return load_pem_parameters(fh.read()).parameter_numbers().p.bit_length()
    except Exception:
        return None


def evaluate(store, sid, is_demo=False):
    """Run rules on assets seen in this scan; re-verify open findings on re-scanned assets."""
    seen = store.query("SELECT * FROM assets WHERE scan_id=?", (sid,))
    produced = set()
    n = 0
    for a in seen:
        a["attributes"] = json.loads(a["attributes"] or "{}")
        for f in run_rules(a):
            fid = store.add_finding(scan_id=sid, is_demo=is_demo, **f)
            produced.add(fid)
            n += 1
    # findings on assets re-observed in this scan whose condition is no longer present -> verified_fixed
    seen_ids = {a["id"] for a in seen}
    fixed = 0
    for f in store.query("SELECT id, asset_id, verification FROM findings WHERE verification IN ('open','remediation_claimed','retest_failed')"):
        if f["asset_id"] in seen_ids and f["id"] not in produced:
            store.set_verification(f["id"], "verified_fixed", f"condition not observed in scan {sid}")
            fixed += 1
    return dict(findings=n, verified_fixed=fixed)


def run_discovery(store, operator, statement, paths=(), endpoints=(), include_libraries=True,
                  include_windows_stores=False, is_demo=False, progress=None):
    say = progress or (lambda *a: None)
    scope = dict(paths=list(paths), endpoints=[f"{h}:{p}" for h, p in endpoints], libraries=include_libraries,
                 windows_stores=include_windows_stores)
    auth = store.add_authorisation(operator, statement, canon(scope))
    sid = store.start_scan(auth, canon(scope), canon(platform_info()), f"aegis-{__version__}", is_demo)
    obs = dict(certificates=[], keyfiles=[], configs=[], libraries=[], manifests=[], endpoints=[])
    errors = []
    if paths:
        say("certificates and key files")
        c, k, x, st = C.scan_paths(paths)
        obs["certificates"] += c
        obs["keyfiles"] += k + x
        errors += st["errors"]
        say("configuration files")
        obs["configs"] += G.scan_configs(paths)
        say("dependency manifests")
        obs["manifests"] += I.scan_manifests([p for p in paths if os.path.isdir(p)])
    if include_windows_stores:
        wc, _ = C.scan_windows_stores()
        obs["certificates"] += [c for c in wc if c.get("kind") == "certificate"]
    if include_libraries:
        say("cryptographic libraries")
        obs["libraries"] += I.detect_libraries()
    if endpoints:
        from .tls_probe import probe
        for h, p in endpoints:
            say(f"TLS handshake {h}:{p}")
            obs["endpoints"].append(probe(h, p))
    say("storing evidence")
    cnt = ingest(store, sid, obs, is_demo)
    say("evaluating rules")
    ev = evaluate(store, sid, is_demo)
    summary = dict(cnt, **ev, certificates=len(obs["certificates"]), keyfiles=len(obs["keyfiles"]),
                   configs=len(obs["configs"]), libraries=len(obs["libraries"]), manifests=len(obs["manifests"]),
                   endpoints=len(obs["endpoints"]), errors=len(errors))
    store.finish_scan(sid, "completed", summary)
    return sid, summary
