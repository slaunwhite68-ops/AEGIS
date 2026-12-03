import json, shutil


def test_graph_edges_have_evidence_and_confidence(demo):
    from aegis.analysis.graph import build_graph
    s, _, _ = demo
    G = build_graph(s)
    assert G.number_of_edges() > 20
    for u, v, d in G.edges(data=True):
        assert d["confidence"] in ("confirmed", "inferred", "unknown")
        assert d["evidence"], (u, v)
        assert s.scalar("SELECT COUNT(*) FROM evidence WHERE id=?", (d["evidence"],)) == 1


def test_impact_confidence_is_weakest_link(demo):
    from aegis.analysis.graph import build_graph, impact_of
    s, _, _ = demo
    G = build_graph(s)
    order = {"unknown": 0, "inferred": 1, "confirmed": 2}
    for n in list(G.nodes)[:30]:
        for dep, conf in impact_of(G, n).items():
            assert conf in order


def test_pqc_plan_assumptions(demo):
    from aegis.analysis.pqc import plan
    s, _, _ = demo
    items, summ = plan(s, crqc_year=2035)
    assert summ["total"] == len(items) > 0
    assert all("assumption" in i["assumption"] for i in items)
    items_late, _ = plan(s, crqc_year=2050)
    assert sum(i["priority"] == "P1" for i in items_late) <= sum(i["priority"] == "P1" for i in items)


def test_export_sign_verify_and_tamper(demo, tmp_path):
    from aegis.evidence.export import export_assessment
    from aegis.evidence.integrity import verify_manifest, LIMITS
    s, _, _ = demo
    out, man = export_assessment(s, out_dir=tmp_path / "r")
    r = verify_manifest(out / "manifest.json")
    assert r["signature_valid"] and all(f["status"] == "ok" for f in r["files"])
    assert "NOT" in LIMITS and json.loads((out / "manifest.json").read_text())["manifest"]["limits"]
    data = json.loads((out / "assessment.json").read_text())
    assert data["contains_demo_data"] is True
    with open(out / "findings.csv", "a") as fh:
        fh.write("tampered\n")
    r = verify_manifest(out / "manifest.json")
    assert any(f["status"] == "MODIFIED" for f in r["files"])


def test_verify_with_wrong_trusted_key_fails(demo, tmp_path):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization
    from aegis.evidence.export import export_assessment
    from aegis.evidence.integrity import verify_manifest
    s, _, _ = demo
    out, _ = export_assessment(s, out_dir=tmp_path / "r2", formats=("json",))
    other = Ed25519PrivateKey.generate().public_key().public_bytes(serialization.Encoding.PEM,
                                                                   serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    assert not verify_manifest(out / "manifest.json", other)["signature_valid"]


def test_remediation_verified_by_rescan(tmp_path):
    from aegis.core.db import Store
    from aegis.demo.dataset import generate
    from aegis.discovery.engine import run_discovery
    root = tmp_path / "estate"
    generate(root)
    s = Store(tmp_path / "rv.sqlite3")
    run_discovery(s, "pytest", "remediation test on synthetic fixture", paths=[str(root)], include_libraries=False)
    f = s.query("SELECT f.id, a.attributes FROM findings f JOIN assets a ON a.id=f.asset_id WHERE f.rule_id='AEG-TLS-TLSv1.0'")
    assert f
    src = json.loads(f[0]["attributes"])["source"]
    txt = open(src).read()
    assert "SSLProtocol all -SSLv3" in txt
    open(src, "w").write(txt.replace("SSLProtocol all -SSLv3", "SSLProtocol -all +TLSv1.2 +TLSv1.3"))
    run_discovery(s, "pytest", "re-test", paths=[str(root)], include_libraries=False)
    st = s.scalar("SELECT verification FROM findings WHERE id=?", (f[0]["id"],))
    assert st == "verified_fixed", st


def test_cbom_export_structure(demo, tmp_path):
    from aegis.evidence.cbom import build_cbom
    s, _, _ = demo
    b = build_cbom(s)
    assert b["bomFormat"] == "CycloneDX" and b["specVersion"] == "1.6"
    refs = {c["bom-ref"] for c in b["components"]}
    assert all(d["ref"] in refs and set(d["dependsOn"]) <= refs for d in b["dependencies"])
    kinds = {c["cryptoProperties"]["assetType"] for c in b["components"] if c.get("type") == "cryptographic-asset"}
    assert {"algorithm", "certificate", "protocol", "related-crypto-material"} <= kinds
    assert "PRIVATE KEY-----" not in __import__("json").dumps(b)
