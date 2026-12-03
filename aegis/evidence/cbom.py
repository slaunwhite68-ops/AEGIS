"""Export the inventory as a CycloneDX 1.6 Cryptography Bill of Materials (CBOM), for interoperability with
CBOM tooling (e.g. PQCA CBOMkit viewers). Mapping is partial and documented in KNOWN_LIMITATIONS.md:
algorithms, certificates, protocols and key-file references become `cryptographic-asset` components;
AEGIS relationships become `dependencies`; AEGIS evidence ids and confidence are kept as properties so the
evidence link is not lost."""
import json
import uuid
from datetime import datetime, timezone

from .. import __version__

PRIMITIVE = {"RSA": "pke", "EC": "signature", "Ed25519": "signature", "Ed448": "signature", "DSA": "signature",
             "DH": "key-agree", "ML-KEM": "kem", "ML-DSA": "signature", "SLH-DSA": "signature"}


def _ref(aid):
    return "aegis:" + aid


def _prune(x):
    """Drop None values and empty dicts/lists so the document matches the CycloneDX schema (which types every
    field and forbids nulls). Keeps 0 and False."""
    if isinstance(x, dict):
        out = {}
        for k, v in x.items():
            v = _prune(v)
            if v is not None and v != {} and v != []:
                out[k] = v
        return out
    if isinstance(x, list):
        return [_prune(v) for v in x]
    return x


def build_cbom(store, include_demo=True):
    q = "" if include_demo else " WHERE is_demo=0"
    comps = []
    for a in store.query("SELECT * FROM assets" + q):  # nosec B608 - interpolated part is a hardcoded constant (table name or `is_demo` filter), never user input
        at = json.loads(a["attributes"] or "{}")
        k = a["kind"]
        props = [dict(name="aegis:asset_id", value=a["id"]), dict(name="aegis:kind", value=k),
                 dict(name="aegis:demo", value=str(bool(a["is_demo"])).lower())]
        c = {"bom-ref": _ref(a["id"]), "name": a["name"], "properties": props}
        if k == "algorithm":
            fam = a["name"].split("-")[0]
            c.update(type="cryptographic-asset", cryptoProperties=dict(
                assetType="algorithm", algorithmProperties=dict(primitive=PRIMITIVE.get(fam, "other"),
                                                                 parameterSetIdentifier=a["name"].partition("-")[2] or None,
                                                                 nistQuantumSecurityLevel=0 if fam in ("RSA", "EC", "DSA", "DH", "Ed25519", "Ed448") else None)))
        elif k == "certificate":
            pk = at.get("public_key", {})
            c.update(type="cryptographic-asset", cryptoProperties=dict(assetType="certificate", certificateProperties=dict(
                subjectName=at.get("subject"), issuerName=at.get("issuer"), notValidBefore=at.get("not_before"),
                notValidAfter=at.get("not_after"), certificateFormat="X.509",
                signatureAlgorithmRef=_ref("SIG-" + str(at.get("signature_algorithm"))),
                subjectPublicKeyRef=_ref("ALG-" + (pk.get("detail") or pk.get("algorithm") or "unknown").replace(" ", "_")))))
            if at.get("source"):
                c["evidence"] = dict(occurrences=[dict(location=at["source"])])
        elif k == "protocol":
            c.update(type="cryptographic-asset", cryptoProperties=dict(assetType="protocol", protocolProperties=dict(
                type="tls" if a["name"].startswith("TLS") else "other", version=a["name"].replace("TLSv", ""))))
        elif k in ("private_key_file", "key_container"):
            c.update(type="cryptographic-asset", cryptoProperties=dict(assetType="related-crypto-material",
                                                                       relatedCryptoMaterialProperties=dict(type="private-key", state="active")))
            if at.get("source"):
                c["evidence"] = dict(occurrences=[dict(location=at["source"])])
            props.append(dict(name="aegis:note", value="key material not read; metadata only"))
        elif k in ("library", "package"):
            c.update(type="library", version=str(at.get("version", "")))
        else:
            c.update(type="data" if k.endswith("config") else "application")
        comps.append(c)
    deps = {}
    for r in store.query("SELECT * FROM relationships" + q):  # nosec B608 - interpolated part is a hardcoded constant (table name or `is_demo` filter), never user input
        deps.setdefault(_ref(r["src"]), []).append(_ref(r["dst"]))
    rel_props = [dict(name=f"aegis:edge:{r['src']}->{r['dst']}",
                      value=f"{r['rel_type']};confidence={r['confidence']};evidence={r['evidence_id']}")
                 for r in store.query("SELECT * FROM relationships" + q)]  # nosec B608 - interpolated part is a hardcoded constant (table name or `is_demo` filter), never user input
    known = {c["bom-ref"] for c in comps}
    for refs in deps.values():
        for d in refs:
            if d not in known:
                comps.append({"bom-ref": d, "type": "data", "name": d[6:], "properties": [dict(name="aegis:placeholder", value="true")]})
                known.add(d)
    bom = {"bomFormat": "CycloneDX", "specVersion": "1.6", "serialNumber": f"urn:uuid:{uuid.uuid4()}", "version": 1,
            "metadata": {"timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                         "tools": {"components": [{"type": "application", "name": "AEGIS", "version": __version__}]},
                         "properties": rel_props[:5000] + [dict(name="aegis:limits", value="Observations as collected by "
                                                                "AEGIS; edge confidence: confirmed/inferred/unknown.")]},
            "components": comps,
            "dependencies": [dict(ref=k, dependsOn=sorted(set(v))) for k, v in deps.items()]}
    return _prune(bom)
