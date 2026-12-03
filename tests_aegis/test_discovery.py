import json, os
from datetime import datetime, timezone, timedelta


def test_demo_estate_ingested(demo):
    s, root, summary = demo
    assert s.scalar("SELECT COUNT(*) FROM assets") > 20
    assert s.scalar("SELECT COUNT(*) FROM assets WHERE is_demo=0") == 0, "demo rows must be flagged"
    assert s.scalar("SELECT COUNT(*) FROM findings") > 10
    assert s.scalar("SELECT COUNT(*) FROM evidence") > 0
    # every scan is preceded by a recorded authorisation
    for sc in s.query("SELECT authorisation_id FROM scans"):
        assert s.scalar("SELECT COUNT(*) FROM authorisations WHERE id=?", (sc["authorisation_id"],)) == 1


def test_private_keys_never_parsed_or_stored(demo):
    s, root, _ = demo
    key_bodies = []
    for dp, _, fs in os.walk(root):
        for f in fs:
            if f.endswith(".key"):
                txt = open(os.path.join(dp, f)).read()
                lines = [l for l in txt.splitlines() if l and not l.startswith("-----")]
                key_bodies += lines[1:3]
    assert key_bodies, "fixture should contain key files"
    blob = "\n".join(r["observation"] or "" for r in s.query("SELECT observation FROM evidence"))
    blob += "\n".join(r["attributes"] or "" for r in s.query("SELECT attributes FROM assets"))
    for b in key_bodies:
        assert b not in blob
    assert "PRIVATE KEY-----" not in blob.replace("PRIVATE KEY\"", "")


def test_scan_file_records_label_only(tmp_path):
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization
    from aegis.discovery.certs import scan_file
    k = rsa.generate_private_key(public_exponent=65537, key_size=1024)
    p = tmp_path / "x.pem"
    p.write_bytes(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    certs, keys, cont = scan_file(str(p))
    assert len(keys) == 1 and keys[0]["pem_label"] == "PRIVATE KEY"
    assert set(keys[0]) <= {"kind", "source", "pem_label", "encrypted", "key_type_hint", "size", "permissions"}


def test_scan_is_read_only(demo, tmp_path):
    from aegis.core.db import Store
    from aegis.discovery.engine import run_discovery
    s, root, _ = demo
    before = {}
    for dp, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(dp, f)
            st = os.stat(p)
            before[p] = (st.st_mtime_ns, st.st_size, open(p, "rb").read())
    s2 = Store(tmp_path / "ro.sqlite3")
    run_discovery(s2, "pytest", "read-only check of synthetic fixture", paths=[str(root)], include_libraries=False)
    for p, (m, sz, data) in before.items():
        st = os.stat(p)
        assert (st.st_mtime_ns, st.st_size) == (m, sz) and open(p, "rb").read() == data


def _cert_asset(**attrs):
    base = dict(public_key=dict(algorithm="RSA", key_bits=2048), not_after=(datetime.now(timezone.utc) + timedelta(days=400)).isoformat(),
                not_before=(datetime.now(timezone.utc) - timedelta(days=10)).isoformat(), signature_hash="sha256", self_signed=False)
    base.update(attrs)
    return dict(id="CERT-x", kind="certificate", name="x", attributes=base)


def test_rules_sha1_fixture_and_small_rsa():
    from aegis.analysis.rules import certificate_rules
    ids = {f["rule_id"] for f in certificate_rules(_cert_asset(signature_hash="sha1", signature_algorithm="sha1WithRSAEncryption"))}
    assert "AEG-SIG-001" in ids
    ids = {f["rule_id"] for f in certificate_rules(_cert_asset(signature_hash="sha1", self_signed=True))}
    assert "AEG-SIG-001" not in ids and "AEG-SIG-002" in ids
    ids = {f["rule_id"] for f in certificate_rules(_cert_asset(public_key=dict(algorithm="RSA", key_bits=1024)))}
    assert "AEG-KEY-001" in ids


def test_pqc_wording_never_claims_break(demo):
    s, _, _ = demo
    for f in s.query("SELECT title, observation, remediation FROM findings WHERE rule_id LIKE 'AEG-PQC%'"):
        txt = " ".join(f.values()).lower()
        assert "is broken" not in txt and "has been broken" not in txt and "compromised" not in txt


def test_config_parsers_detect_legacy_tls(demo):
    s, _, _ = demo
    rules = {r["rule_id"] for r in s.query("SELECT rule_id FROM findings")}
    assert {"AEG-TLS-TLSv1.0", "AEG-TLS-CIPH"} <= rules or any(r.startswith("AEG-TLS-TLSv1") for r in rules)
    assert any(r.startswith("AEG-SSH") for r in rules)
    assert "AEG-LIB-EOL" in rules
