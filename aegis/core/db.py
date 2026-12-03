"""SQLite evidence store with a tamper-evident (hash-chained) audit log.

Integrity model (see docs/aegis/SECURITY_THREAT_MODEL.md):
* every write to findings / evidence / relationships / experiments / authorisations appends an audit row;
* audit row hash = SHA-256(prev_hash || canonical JSON of the row), so editing or deleting any earlier row
  breaks verification from that point on;
* this detects tampering by someone who does not recompute the whole chain. It does NOT prove that the
  original observation was true, and an attacker with write access could rebuild the chain. Exports
  therefore also carry the chain head inside a signed manifest (aegis.evidence.integrity).
"""
import json
import sqlite3
import hashlib
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .paths import default_db

SCHEMA_VERSION = 1
GENESIS = "0" * 64

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS audit_log(
  seq INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
  object_type TEXT, object_id TEXT, details TEXT, prev_hash TEXT NOT NULL, hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS authorisations(
  id TEXT PRIMARY KEY, ts TEXT, operator TEXT, statement TEXT, scope TEXT, expires TEXT);
CREATE TABLE IF NOT EXISTS scans(
  id TEXT PRIMARY KEY, ts_start TEXT, ts_end TEXT, authorisation_id TEXT, scope TEXT, status TEXT,
  platform TEXT, collector_version TEXT, is_demo INTEGER DEFAULT 0, summary TEXT);
CREATE TABLE IF NOT EXISTS assets(
  id TEXT PRIMARY KEY, kind TEXT, name TEXT, attributes TEXT, first_seen TEXT, last_seen TEXT,
  scan_id TEXT, is_demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS evidence(
  id TEXT PRIMARY KEY, scan_id TEXT, ts TEXT, method TEXT, source TEXT, observation TEXT,
  sha256 TEXT, collector_version TEXT, is_demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS relationships(
  id TEXT PRIMARY KEY, src TEXT, dst TEXT, rel_type TEXT, confidence TEXT, evidence_id TEXT,
  rationale TEXT, scan_id TEXT, is_demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS findings(
  id TEXT PRIMARY KEY, asset_id TEXT, rule_id TEXT, title TEXT, detection_method TEXT, observation TEXT,
  evidence_ids TEXT, ts TEXT, confidence TEXT, severity TEXT, standards TEXT, remediation TEXT,
  verification TEXT, verification_note TEXT, scan_id TEXT, fingerprint TEXT, is_demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS experiments(
  id TEXT PRIMARY KEY, ts TEXT, kind TEXT, params TEXT, status TEXT, claim_type TEXT, summary TEXT,
  result TEXT, verified INTEGER, wall_s REAL, peak_mem_kb REAL, code_version TEXT, source TEXT,
  is_demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS reports(
  id TEXT PRIMARY KEY, ts TEXT, path TEXT, format TEXT, sha256 TEXT, manifest TEXT);
CREATE INDEX IF NOT EXISTS ix_find_asset ON findings(asset_id);
CREATE INDEX IF NOT EXISTS ix_rel_src ON relationships(src);
CREATE INDEX IF NOT EXISTS ix_rel_dst ON relationships(dst);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def sha256(data) -> str:
    if isinstance(data, str):
        data = data.encode()
    return hashlib.sha256(data).hexdigest()


class Store:
    def __init__(self, path=None, actor="local-user"):
        self.path = Path(path) if path else default_db()
        self.actor = actor
        self._lock = threading.RLock()
        self.con = sqlite3.connect(str(self.path), check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA journal_mode=WAL")
        self.con.executescript(SCHEMA)
        if not self.get_meta("schema_version"):
            self.set_meta("schema_version", str(SCHEMA_VERSION))
            self.set_meta("created", now())

    # ---------------------------------------------------------------- meta
    def get_meta(self, key, default=None):
        r = self.con.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return r[0] if r else default

    def set_meta(self, key, value):
        with self._lock, self.con:
            self.con.execute("INSERT OR REPLACE INTO meta(key,value) VALUES(?,?)", (key, value))

    # ---------------------------------------------------------------- audit chain
    def audit(self, action, object_type=None, object_id=None, details=None, actor=None):
        with self._lock, self.con:
            row = self.con.execute("SELECT hash FROM audit_log ORDER BY seq DESC LIMIT 1").fetchone()
            prev = row[0] if row else GENESIS
            entry = dict(ts=now(), actor=actor or self.actor, action=action, object_type=object_type,
                         object_id=object_id, details=details or {})
            h = sha256(prev + canon(entry))
            self.con.execute("INSERT INTO audit_log(ts,actor,action,object_type,object_id,details,prev_hash,hash)"
                             " VALUES(?,?,?,?,?,?,?,?)", (entry["ts"], entry["actor"], action, object_type,
                                                          object_id, canon(entry["details"]), prev, h))
            return h

    def verify_audit_chain(self):
        """Recompute every hash. Returns dict(ok, rows, first_bad_seq, head)."""
        prev = GENESIS
        n = 0
        for r in self.con.execute("SELECT * FROM audit_log ORDER BY seq"):
            entry = dict(ts=r["ts"], actor=r["actor"], action=r["action"], object_type=r["object_type"],
                         object_id=r["object_id"], details=json.loads(r["details"]))
            h = sha256(prev + canon(entry))
            if r["prev_hash"] != prev or r["hash"] != h:
                return dict(ok=False, rows=n, first_bad_seq=r["seq"], head=None)
            prev = h
            n += 1
        return dict(ok=True, rows=n, first_bad_seq=None, head=prev)

    def audit_head(self):
        r = self.con.execute("SELECT hash, seq FROM audit_log ORDER BY seq DESC LIMIT 1").fetchone()
        return (r[0], r[1]) if r else (GENESIS, 0)

    # ---------------------------------------------------------------- generic helpers
    def _insert(self, table, row, audit_action=None):
        cols = ",".join(row)
        q = ",".join("?" * len(row))
        vals = [canon(v) if isinstance(v, (dict, list)) else v for v in row.values()]
        with self._lock, self.con:
            self.con.execute(f"INSERT OR REPLACE INTO {table}({cols}) VALUES({q})", vals)
        if audit_action:
            self.audit(audit_action, table, row.get("id"), {k: row[k] for k in list(row)[:6]})
        return row.get("id")

    def query(self, sql, params=()):
        return [dict(r) for r in self.con.execute(sql, params)]

    def scalar(self, sql, params=()):
        r = self.con.execute(sql, params).fetchone()
        return r[0] if r else None

    # ---------------------------------------------------------------- domain writes
    def add_authorisation(self, operator, statement, scope, expires=None):
        aid = "AUTH-" + uuid.uuid4().hex[:12]
        self._insert("authorisations", dict(id=aid, ts=now(), operator=operator, statement=statement,
                                            scope=scope, expires=expires), "authorisation.recorded")
        return aid

    def start_scan(self, authorisation_id, scope, platform, collector_version, is_demo=False):
        sid = "SCAN-" + uuid.uuid4().hex[:12]
        self._insert("scans", dict(id=sid, ts_start=now(), ts_end=None, authorisation_id=authorisation_id,
                                   scope=scope, status="running", platform=platform,
                                   collector_version=collector_version, is_demo=int(is_demo), summary=None),
                     "scan.started")
        return sid

    def finish_scan(self, sid, status, summary):
        with self._lock, self.con:
            self.con.execute("UPDATE scans SET ts_end=?, status=?, summary=? WHERE id=?",
                             (now(), status, canon(summary), sid))
        self.audit("scan.finished", "scans", sid, dict(status=status, **{k: summary[k] for k in list(summary)[:8]}))

    def upsert_asset(self, asset_id, kind, name, attributes, scan_id, is_demo=False):
        ex = self.con.execute("SELECT first_seen FROM assets WHERE id=?", (asset_id,)).fetchone()
        first = ex[0] if ex else now()
        self._insert("assets", dict(id=asset_id, kind=kind, name=name, attributes=attributes, first_seen=first,
                                    last_seen=now(), scan_id=scan_id, is_demo=int(is_demo)))
        return asset_id

    def add_evidence(self, scan_id, method, source, observation, collector_version, is_demo=False):
        body = canon(observation)
        eid = "EV-" + sha256(scan_id + method + source + body)[:16]
        self._insert("evidence", dict(id=eid, scan_id=scan_id, ts=now(), method=method, source=source,
                                      observation=observation, sha256=sha256(body),
                                      collector_version=collector_version, is_demo=int(is_demo)),
                     "evidence.recorded")
        return eid

    def add_relationship(self, src, dst, rel_type, confidence, evidence_id, rationale, scan_id, is_demo=False):
        rid = "REL-" + sha256(src + "|" + dst + "|" + rel_type)[:16]
        self._insert("relationships", dict(id=rid, src=src, dst=dst, rel_type=rel_type, confidence=confidence,
                                           evidence_id=evidence_id, rationale=rationale, scan_id=scan_id,
                                           is_demo=int(is_demo)), "relationship.recorded")
        return rid

    def next_finding_id(self):
        year = now()[:4]
        n = self.scalar("SELECT COUNT(*) FROM findings WHERE id LIKE ?", (f"AEG-{year}-%",)) or 0
        return f"AEG-{year}-{n + 1:05d}"

    def add_finding(self, **f):
        """Required: asset_id, rule_id, title, detection_method, observation, evidence_ids, confidence, severity,
        standards, remediation. A finding with the same fingerprint (asset+rule) is updated, not duplicated."""
        fp = sha256(f["asset_id"] + "|" + f["rule_id"])
        ex = self.con.execute("SELECT id, verification FROM findings WHERE fingerprint=?", (fp,)).fetchone()
        fid = ex[0] if ex else self.next_finding_id()
        status = f.get("verification") or (ex[1] if ex else "open")
        if ex and ex[1] in ("verified_fixed", "remediation_claimed"):
            status = "retest_failed"        # condition observed again after a claimed / verified fix
        row = dict(id=fid, asset_id=f["asset_id"], rule_id=f["rule_id"], title=f["title"],
                   detection_method=f["detection_method"], observation=f["observation"],
                   evidence_ids=f["evidence_ids"], ts=now(), confidence=f["confidence"], severity=f["severity"],
                   standards=f["standards"], remediation=f["remediation"], verification=status,
                   verification_note=f.get("verification_note", ""), scan_id=f.get("scan_id"),
                   fingerprint=fp, is_demo=int(f.get("is_demo", False)))
        self._insert("findings", row, "finding.recorded" if not ex else "finding.reobserved")
        return fid

    def set_verification(self, finding_id, status, note):
        with self._lock, self.con:
            self.con.execute("UPDATE findings SET verification=?, verification_note=? WHERE id=?",
                             (status, note, finding_id))
        self.audit("finding.verification", "findings", finding_id, dict(status=status, note=note))

    def add_experiment(self, kind, params, status, claim_type, summary, result, verified=None, wall_s=None,
                       peak_mem_kb=None, code_version="", source="aegis", is_demo=False, exp_id=None):
        eid = exp_id or "EXP-" + uuid.uuid4().hex[:12]
        self._insert("experiments", dict(id=eid, ts=now(), kind=kind, params=params, status=status,
                                         claim_type=claim_type, summary=summary, result=result,
                                         verified=None if verified is None else int(bool(verified)),
                                         wall_s=wall_s, peak_mem_kb=peak_mem_kb, code_version=code_version,
                                         source=source, is_demo=int(is_demo)), "experiment.recorded")
        return eid

    def add_report(self, path, fmt, digest, manifest):
        rid = "RPT-" + uuid.uuid4().hex[:12]
        self._insert("reports", dict(id=rid, ts=now(), path=str(path), format=fmt, sha256=digest,
                                     manifest=manifest), "report.exported")
        return rid

    def close(self):
        self.con.close()
