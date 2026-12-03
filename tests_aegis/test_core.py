import sqlite3


def test_audit_chain_intact_and_tamper_detected(store):
    for i in range(5):
        store.audit("test.event", "x", str(i), dict(i=i))
    ch = store.verify_audit_chain()
    assert ch["ok"] and ch["rows"] >= 5
    seq = store.scalar("SELECT seq FROM audit_log WHERE object_id='2'")
    with store.con:
        store.con.execute("UPDATE audit_log SET details='{\"i\": 99}' WHERE seq=?", (seq,))
    ch = store.verify_audit_chain()
    assert not ch["ok"] and ch["first_bad_seq"] == seq


def test_audit_chain_detects_deletion(store):
    for i in range(4):
        store.audit("test.event", "x", str(i), {})
    seq = store.scalar("SELECT seq FROM audit_log WHERE object_id='1'")
    with store.con:
        store.con.execute("DELETE FROM audit_log WHERE seq=?", (seq,))
    assert not store.verify_audit_chain()["ok"]


def _finding(store, **kw):
    base = dict(asset_id="CERT-1", rule_id="AEG-T-1", title="t", detection_method="m", observation="o", evidence_ids=[],
                confidence="confirmed", severity="high", standards=[], remediation="r", scan_id="S1")
    base.update(kw)
    return store.add_finding(**base)


def test_finding_dedup_and_retest_failed(store):
    a = _finding(store)
    b = _finding(store)
    assert a == b
    assert store.scalar("SELECT COUNT(*) FROM findings") == 1
    store.set_verification(a, "remediation_claimed", "patched")
    _finding(store)  # observed again after the claim
    assert store.scalar("SELECT verification FROM findings WHERE id=?", (a,)) == "retest_failed"


def test_finding_ids_format(store):
    fid = _finding(store, rule_id="AEG-T-2")
    assert fid.startswith("AEG-") and len(fid.split("-")) == 3
