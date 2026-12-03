"""The ten AEGIS pages. Every figure shown is read from the Store at refresh time; demonstration rows are
labelled wherever they appear."""
import csv
import json
import math
import os
from datetime import datetime, timezone, timedelta

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPen, QBrush, QPainter, QFont
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QPushButton, QLabel, QLineEdit,
                               QComboBox, QSpinBox, QCheckBox, QSplitter, QTabWidget, QFileDialog, QMessageBox,
                               QDialog, QDialogButtonBox, QFormLayout, QPlainTextEdit, QGraphicsView, QGraphicsScene,
                               QGraphicsEllipseItem, QGraphicsLineItem, QGraphicsSimpleTextItem, QScrollArea,
                               QListWidget)

from .common import (Card, KPI, label, make_table, fill_table, json_view, Worker, mpl_canvas, style_ax, hbox,
                     SEV, CONF, CLAIM, ACCENT, MUTED, TEXT, PANEL, BORDER)
from ..core.models import Verification, SEVERITY_ORDER
from ..core.paths import data_dir, reports_dir

SEV_COL = dict(severity=SEV, worst=SEV)
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def J(x):
    try:
        return json.loads(x) if isinstance(x, str) else (x or {})
    except Exception:
        return {}


class Page(QWidget):
    title = ""
    subtitle = ""

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.store = app.store
        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 16, 22, 16)
        top = QHBoxLayout()
        tl = QVBoxLayout()
        tl.addWidget(label(self.title, "h1"))
        tl.addWidget(label(self.subtitle, "muted", wrap=True))
        top.addLayout(tl, 1)
        self.demo_badge = label("DEMONSTRATION DATA PRESENT", "demo")
        self.demo_badge.setToolTip("Some rows on this page come from the synthetic 'Example Ltd (DEMO)' estate. "
                                   "They are marked DEMO and can be removed in Settings.")
        top.addWidget(self.demo_badge, 0, Qt.AlignTop)
        outer.addLayout(top)
        self.body = QVBoxLayout()
        outer.addLayout(self.body, 1)
        self.workers = []

    def has_demo(self):
        return bool(self.store.scalar("SELECT COUNT(*) FROM assets WHERE is_demo=1"))

    def refresh(self):
        self.demo_badge.setVisible(self.has_demo())

    def run_bg(self, fn, done, *a, **k):
        w = Worker(fn, *a, **k)
        w.done.connect(done)
        w.failed.connect(lambda tb: QMessageBox.critical(self, "Task failed", tb[-3000:]))
        w.finished.connect(lambda: self.workers.remove(w) if w in self.workers else None)
        self.workers.append(w)
        self.app.status(f"{self.title}: running…")
        w.start()
        return w


def demo_tag(rows):
    for r in rows:
        if "is_demo" in r:
            r["data"] = "DEMO" if r["is_demo"] else "real"
    return rows


# ============================================================================ 1 Dashboard
class Dashboard(Page):
    title = "Dashboard"
    subtitle = "Every figure is computed from the local evidence store at the moment of display."

    def __init__(self, app):
        super().__init__(app)
        g = QGridLayout()
        self.k = dict(assets=KPI("Assets discovered"), open=KPI("Open findings", SEV["high"]),
                      qv=KPI("Quantum-vulnerable public-key uses", SEV["medium"]),
                      exp=KPI("Certificates expiring ≤ 90 days / expired", SEV["critical"]),
                      fixed=KPI("Findings verified fixed by re-scan", "#30a46c"),
                      audit=KPI("Audit chain", ACCENT))
        for i, w in enumerate(self.k.values()):
            g.addWidget(w, 0, i)
        self.body.addLayout(g)
        mid = QHBoxLayout()
        c1 = Card("Open findings by severity")
        self.cv1, self.f1 = mpl_canvas(4, 2.6)
        c1.lay.addWidget(self.cv1)
        c2 = Card("Public-key algorithms in use")
        self.cv2, self.f2 = mpl_canvas(4, 2.6)
        c2.lay.addWidget(self.cv2)
        c3 = Card("Research experiments by claim type")
        self.cv3, self.f3 = mpl_canvas(4, 2.6)
        c3.lay.addWidget(self.cv3)
        for c in (c1, c2, c3):
            mid.addWidget(c, 1)
        self.body.addLayout(mid, 2)
        bot = QHBoxLayout()
        c4 = Card("Highest-impact weaknesses (graph blast radius)")
        self.t_top = make_table(["Asset", "Kind", "Worst", "Confirmed deps", "Inferred deps", "Data"])
        c4.lay.addWidget(self.t_top)
        c5 = Card("Recent audit events")
        self.t_audit = make_table(["Seq", "Time (UTC)", "Actor", "Action", "Object"])
        c5.lay.addWidget(self.t_audit)
        bot.addWidget(c4, 3)
        bot.addWidget(c5, 2)
        self.body.addLayout(bot, 2)

    def refresh(self):
        super().refresh()
        s = self.store
        na = s.scalar("SELECT COUNT(*) FROM assets")
        nd = s.scalar("SELECT COUNT(*) FROM assets WHERE is_demo=1")
        self.k["assets"].set(na, f"{nd} demo" if nd else "no demo rows")
        op = s.query("SELECT severity, COUNT(*) n FROM findings WHERE verification NOT IN ('verified_fixed','false_positive','accepted_risk') GROUP BY severity")
        tot = sum(r["n"] for r in op)
        self.k["open"].set(tot, "  ".join(f"{r['severity']} {r['n']}" for r in sorted(op, key=lambda r: SEVERITY_ORDER[r["severity"]])))
        qv = s.scalar("SELECT COUNT(*) FROM findings WHERE rule_id LIKE 'AEG-PQC%' AND verification NOT IN ('verified_fixed','false_positive')")
        self.k["qv"].set(qv, "migration need, not a break (NIST IR 8547)")
        today = datetime.now(timezone.utc)
        soon = expired = 0
        for a in s.query("SELECT attributes FROM assets WHERE kind='certificate'"):
            na_ = J(a["attributes"]).get("not_after")
            if na_:
                try:
                    d = datetime.fromisoformat(na_.replace("Z", "+00:00"))
                    if d.tzinfo is None:
                        d = d.replace(tzinfo=timezone.utc)
                    if d < today:
                        expired += 1
                    elif d < today + timedelta(days=90):
                        soon += 1
                except Exception:
                    pass
        self.k["exp"].set(f"{soon} / {expired}")
        self.k["fixed"].set(s.scalar("SELECT COUNT(*) FROM findings WHERE verification='verified_fixed'"))
        ch = s.verify_audit_chain()
        self.k["audit"].set("INTACT" if ch["ok"] else "BROKEN", f"{ch['rows']} rows, head {ch['head'][:12]}…" if ch["ok"]
                            else f"first bad row {ch['first_bad_seq']}")
        self.k["audit"].value.setStyleSheet(f"color:{'#30a46c' if ch['ok'] else SEV['critical']};")
        # charts
        ax = self.f1.clear() or self.f1.add_subplot(111)
        style_ax(ax)
        sev = ["critical", "high", "medium", "low", "info"]
        vals = [next((r["n"] for r in op if r["severity"] == x), 0) for x in sev]
        ax.bar(sev, vals, color=[SEV[x] for x in sev])
        for i, v in enumerate(vals):
            ax.text(i, v, str(v), ha="center", va="bottom", color=TEXT, fontsize=8)
        ax.set_ylabel("findings")
        if not tot:
            ax.text(0.5, 0.5, "no findings stored", transform=ax.transAxes, ha="center", color=MUTED)
        self.f1.tight_layout()
        self.cv1.draw()
        ax = self.f2.clear() or self.f2.add_subplot(111)
        style_ax(ax)
        algs = s.query("SELECT name, COUNT(*) n FROM assets a JOIN relationships r ON r.dst=a.id WHERE a.kind='algorithm' "
                       "AND r.rel_type='uses_public_key_algorithm' GROUP BY a.id ORDER BY n DESC LIMIT 8")
        if algs:
            ax.barh([a["name"] for a in algs][::-1], [a["n"] for a in algs][::-1], color=ACCENT)
            ax.set_xlabel("certificates")
        else:
            ax.text(0.5, 0.5, "no keys discovered yet", transform=ax.transAxes, ha="center", color=MUTED)
        self.f2.tight_layout()
        self.cv2.draw()
        ax = self.f3.clear() or self.f3.add_subplot(111)
        style_ax(ax)
        ex = s.query("SELECT claim_type, COUNT(*) n FROM experiments GROUP BY claim_type")
        if ex:
            ax.bar([e["claim_type"] for e in ex], [e["n"] for e in ex], color=[CLAIM.get(e["claim_type"], MUTED) for e in ex])
            ax.set_ylabel("records")
        else:
            ax.text(0.5, 0.5, "no experiments yet", transform=ax.transAxes, ha="center", color=MUTED)
        self.f3.tight_layout()
        self.cv3.draw()
        from ..analysis.graph import build_graph, weakness_origins
        G = build_graph(s)
        rows = weakness_origins(G)[:12]
        for r in rows:
            r["data"] = "DEMO" if G.nodes[r["node"]]["is_demo"] else "real"
        fill_table(self.t_top, rows, ["name", "kind", "worst", "dependants_confirmed", "dependants_inferred", "data"], SEV_COL)
        fill_table(self.t_audit, s.query("SELECT seq, ts, actor, action, object_id FROM audit_log ORDER BY seq DESC LIMIT 40"),
                   ["seq", "ts", "actor", "action", "object_id"])


# ============================================================================ 2 Estate
class DiscoveryDialog(QDialog):
    def __init__(self, parent, defaults):
        super().__init__(parent)
        self.setWindowTitle("New authorised discovery")
        self.setMinimumWidth(620)
        f = QFormLayout(self)
        f.addRow(label("AEGIS only reads. It never extracts or parses private keys (they are recorded by file label "
                       "and permissions only) and never changes the systems it inspects. Scan only systems you are "
                       "authorised to assess; the statement below is stored in the tamper-evident audit log.", wrap=True))
        self.operator = QLineEdit(defaults.get("actor", ""))
        self.statement = QPlainTextEdit()
        self.statement.setPlaceholderText("e.g. 'Authorised by J. Smith (CISO) under change CR-1234 for hosts in the "
                                          "build network, 3-5 Dec 2026.'")
        self.statement.setFixedHeight(70)
        self.paths = QPlainTextEdit("\n".join(defaults.get("paths", [])))
        self.paths.setFixedHeight(90)
        self.endpoints = QLineEdit()
        self.endpoints.setPlaceholderText("host:port, host:port (optional; TLS handshakes to authorised endpoints only)")
        self.libs = QCheckBox("Detect cryptographic libraries on this host")
        self.libs.setChecked(True)
        self.win = QCheckBox("Read the Windows certificate stores (Windows only)")
        self.win.setChecked(os.name == "nt")
        self.win.setEnabled(os.name == "nt")
        self.ack = QCheckBox("I confirm I am authorised to assess every path and endpoint listed")
        f.addRow("Operator", self.operator)
        f.addRow("Authorisation statement", self.statement)
        f.addRow("Paths (one per line)", self.paths)
        f.addRow("Endpoints", self.endpoints)
        f.addRow(self.libs)
        f.addRow(self.win)
        f.addRow(self.ack)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        f.addRow(bb)

    def _ok(self):
        if not self.ack.isChecked() or len(self.statement.toPlainText().strip()) < 10 or not self.operator.text().strip():
            QMessageBox.warning(self, "Authorisation required", "Enter an operator, an authorisation statement of at "
                                "least 10 characters, and tick the confirmation.")
            return
        self.accept()

    def values(self):
        eps = []
        for e in self.endpoints.text().split(","):
            e = e.strip()
            if e:
                h, _, p = e.rpartition(":")
                eps.append((h or e, int(p) if p.isdigit() else 443))
        return dict(operator=self.operator.text().strip(), statement=self.statement.toPlainText().strip(),
                    paths=[p.strip() for p in self.paths.toPlainText().splitlines() if p.strip()], endpoints=eps,
                    include_libraries=self.libs.isChecked(), include_windows_stores=self.win.isChecked())


class Estate(Page):
    title = "Cryptographic Estate"
    subtitle = "Read-only inventory: certificates, keys (metadata only), algorithms, configurations, libraries, manifests and endpoints."

    def __init__(self, app):
        super().__init__(app)
        bar = QHBoxLayout()
        self.kind = QComboBox()
        self.kind.addItem("all kinds")
        self.search = QLineEdit()
        self.search.setPlaceholderText("filter by name or id…")
        b1 = QPushButton("New discovery…")
        b1.setObjectName("primary")
        b1.clicked.connect(self.discover)
        b2 = QPushButton("Load demonstration estate")
        b2.clicked.connect(self.load_demo)
        for w in (self.kind, self.search):
            bar.addWidget(w)
        bar.addStretch(1)
        bar.addWidget(b2)
        bar.addWidget(b1)
        self.body.addLayout(bar)
        sp = QSplitter(Qt.Horizontal)
        self.table = make_table(["Id", "Kind", "Name", "Open findings", "Last seen", "Data"])
        self.table.itemSelectionChanged.connect(self.show_detail)
        sp.addWidget(self.table)
        self.tabs = QTabWidget()
        self.d_attr, self.d_find, self.d_rel, self.d_ev = json_view(), make_table(["Id", "Severity", "Title", "Verification"]), \
            make_table(["Direction", "Relation", "Other", "Confidence", "Evidence", "Rationale"]), json_view()
        self.tabs.addTab(self.d_attr, "Attributes")
        self.tabs.addTab(self.d_find, "Findings")
        self.tabs.addTab(self.d_rel, "Relationships")
        self.tabs.addTab(self.d_ev, "Evidence")
        sp.addWidget(self.tabs)
        sp.setSizes([700, 520])
        self.body.addWidget(sp, 1)
        self.kind.currentTextChanged.connect(lambda *_: self.fill())
        self.search.textChanged.connect(lambda *_: self.fill())

    def refresh(self):
        super().refresh()
        cur = self.kind.currentText()
        self.kind.blockSignals(True)
        self.kind.clear()
        self.kind.addItem("all kinds")
        for r in self.store.query("SELECT DISTINCT kind FROM assets ORDER BY kind"):
            self.kind.addItem(r["kind"])
        i = self.kind.findText(cur)
        self.kind.setCurrentIndex(max(0, i))
        self.kind.blockSignals(False)
        self.fill()

    def fill(self):
        q = ("SELECT a.id, a.kind, a.name, a.last_seen, a.is_demo, (SELECT COUNT(*) FROM findings f WHERE f.asset_id=a.id AND "
             "f.verification NOT IN ('verified_fixed','false_positive')) open FROM assets a")
        rows = demo_tag(self.store.query(q + " ORDER BY open DESC, kind, name"))
        k, t = self.kind.currentText(), self.search.text().lower()
        rows = [r for r in rows if (k == "all kinds" or r["kind"] == k) and (not t or t in r["name"].lower() or t in r["id"].lower())]
        fill_table(self.table, rows, ["id", "kind", "name", "open", "last_seen", "data"])

    def show_detail(self):
        it = self.table.selectedItems()
        if not it:
            return
        aid = it[0].data(Qt.UserRole)["id"]
        a = self.store.query("SELECT * FROM assets WHERE id=?", (aid,))[0]
        self.d_attr.setPlainText(json.dumps(dict(id=a["id"], kind=a["kind"], name=a["name"], demo=bool(a["is_demo"]),
                                                 first_seen=a["first_seen"], last_seen=a["last_seen"],
                                                 attributes=J(a["attributes"])), indent=2))
        fill_table(self.d_find, self.store.query("SELECT id, severity, title, verification FROM findings WHERE asset_id=?", (aid,)),
                   ["id", "severity", "title", "verification"], SEV_COL)
        rels = []
        for r in self.store.query("SELECT * FROM relationships WHERE src=? OR dst=?", (aid, aid)):
            rels.append(dict(dir="→ depends on" if r["src"] == aid else "← used by", rel=r["rel_type"],
                             other=r["dst"] if r["src"] == aid else r["src"], conf=r["confidence"], ev=r["evidence_id"],
                             why=r["rationale"]))
        fill_table(self.d_rel, rels, ["dir", "rel", "other", "conf", "ev", "why"], dict(conf=CONF))
        evids = set(x["ev"] for x in rels if x["ev"])
        for f in self.store.query("SELECT evidence_ids FROM findings WHERE asset_id=?", (aid,)):
            evids |= set(J(f["evidence_ids"]) or [])
        ev = [dict(r) for r in self.store.query(f"SELECT * FROM evidence WHERE id IN ({','.join('?' * len(evids))})", tuple(evids))] if evids else []  # nosec B608 - only the number of `?` placeholders is interpolated; values are bound parameters
        for e in ev:
            e["observation"] = J(e["observation"])
        self.d_ev.setPlainText(json.dumps(ev, indent=2, default=str)[:200000])

    def discover(self):
        d = DiscoveryDialog(self, dict(actor=self.store.actor, paths=[]))
        if d.exec() != QDialog.Accepted:
            return
        v = d.values()
        from ..discovery.engine import run_discovery
        self.run_bg(run_discovery, self._done, self.store, v["operator"], v["statement"], paths=v["paths"],
                    endpoints=v["endpoints"], include_libraries=v["include_libraries"],
                    include_windows_stores=v["include_windows_stores"])

    def _done(self, res):
        sid, summary = res
        self.app.status(f"Discovery {sid} completed")
        QMessageBox.information(self, "Discovery completed", json.dumps(summary, indent=1))
        self.app.refresh_all()

    def load_demo(self):
        from ..demo.dataset import load_demo
        root = data_dir() / "demo_estate"
        self.run_bg(load_demo, self._done, self.store, root)


# ============================================================================ 3 Exposure & Migration
class Exposure(Page):
    title = "Exposure and Migration"
    subtitle = ("Findings with evidence and standards, and a post-quantum migration plan from NIST IR 8547 and NCSC "
                "timelines. RSA/ECC are flagged for planned migration — not as broken.")

    def __init__(self, app):
        super().__init__(app)
        tabs = QTabWidget()
        w1 = QWidget()
        l1 = QVBoxLayout(w1)
        bar = QHBoxLayout()
        self.sev = QComboBox()
        self.sev.addItems(["all severities", "critical", "high", "medium", "low", "info"])
        self.ver = QComboBox()
        self.ver.addItems(["all statuses"] + [v.value for v in Verification])
        self.sev.currentTextChanged.connect(lambda *_: self.fill())
        self.ver.currentTextChanged.connect(lambda *_: self.fill())
        bar.addWidget(self.sev)
        bar.addWidget(self.ver)
        bar.addStretch(1)
        l1.addLayout(bar)
        sp = QSplitter(Qt.Vertical)
        self.t = make_table(["Id", "Severity", "Rule", "Title", "Asset", "Confidence", "Verification", "Data"])
        self.t.itemSelectionChanged.connect(self.detail)
        sp.addWidget(self.t)
        dw = QWidget()
        dl = QHBoxLayout(dw)
        self.dv = json_view()
        dl.addWidget(self.dv, 3)
        vc = Card("Record verification status")
        self.vs = QComboBox()
        self.vs.addItems([v.value for v in Verification if v != Verification.VERIFIED_FIXED])
        self.vnote = QPlainTextEdit()
        self.vnote.setPlaceholderText("note (who, what changed, ticket)…")
        bset = QPushButton("Record status")
        bset.clicked.connect(self.set_status)
        vc.lay.addWidget(label("'verified_fixed' can only be set by a re-scan that no longer observes the condition "
                               "(Verification Lab).", "muted", wrap=True))
        vc.lay.addWidget(self.vs)
        vc.lay.addWidget(self.vnote)
        vc.lay.addWidget(bset)
        dl.addWidget(vc, 1)
        sp.addWidget(dw)
        sp.setSizes([420, 260])
        l1.addWidget(sp)
        tabs.addTab(w1, "Findings")
        w2 = QWidget()
        l2 = QVBoxLayout(w2)
        b2 = QHBoxLayout()
        self.crqc = QSpinBox()
        self.crqc.setRange(2026, 2060)
        self.crqc.setValue(int(self.store.get_meta("crqc_year", "2035")))
        self.crqc.valueChanged.connect(lambda *_: self.fill_plan())
        b2.addWidget(label("CRQC planning year (an assumption, not a forecast):"))
        b2.addWidget(self.crqc)
        b2.addStretch(1)
        self.psum = label("", "muted")
        b2.addWidget(self.psum)
        l2.addLayout(b2)
        self.pt = make_table(["Priority", "Asset", "Usage", "Target", "NCSC phase", "Rationale", "Blockers", "Dependants", "Data"])
        l2.addWidget(self.pt)
        l2.addWidget(label("Sources: NIST IR 8547 (final): quantum-vulnerable algorithms deprecated after 2030 and "
                           "disallowed after 2035. NCSC PQC migration timelines: discovery and plan by 2028, priority "
                           "migration by 2031, complete by 2035. FIPS 203/204/205: ML-KEM, ML-DSA, SLH-DSA.", "muted", wrap=True))
        tabs.addTab(w2, "PQC migration plan")
        self.body.addWidget(tabs, 1)

    def refresh(self):
        super().refresh()
        self.fill()
        self.fill_plan()

    def fill(self):
        q = "SELECT f.*, a.name asset_name FROM findings f LEFT JOIN assets a ON a.id=f.asset_id"
        rows = demo_tag(self.store.query(q))
        s, v = self.sev.currentText(), self.ver.currentText()
        rows = [r for r in rows if (s.startswith("all") or r["severity"] == s) and (v.startswith("all") or r["verification"] == v)]
        rows.sort(key=lambda r: (SEVERITY_ORDER[r["severity"]], r["id"]))
        fill_table(self.t, rows, ["id", "severity", "rule_id", "title", "asset_name", "confidence", "verification", "data"],
                   dict(severity=SEV, confidence=CONF))

    def detail(self):
        it = self.t.selectedItems()
        if not it:
            return
        r = dict(it[0].data(Qt.UserRole))
        for k in ("evidence_ids", "standards"):
            r[k] = J(r[k])
        self.dv.setPlainText(json.dumps(r, indent=2, default=str))

    def set_status(self):
        it = self.t.selectedItems()
        if not it:
            return
        fid = it[0].data(Qt.UserRole)["id"]
        self.store.set_verification(fid, self.vs.currentText(), self.vnote.toPlainText().strip())
        self.app.refresh_all()

    def fill_plan(self):
        from ..analysis.pqc import plan
        self.store.set_meta("crqc_year", str(self.crqc.value()))
        items, s = plan(self.store, crqc_year=self.crqc.value())
        for r in items:
            r["data"] = "DEMO" if r["is_demo"] else "real"
            r["blk"] = ", ".join(r["blockers"])
        fill_table(self.pt, items, ["priority", "asset_name", "usage", "target", "ncsc_phase", "rationale", "blk",
                                    "dependant_count", "data"],
                   dict(priority={"P1": SEV["critical"], "P2": SEV["high"], "P3": SEV["low"]}))
        self.psum.setText(f"{s['total']} items · P1 {s['P1']} · P2 {s['P2']} · P3 {s['P3']} · blocked {s['blocked']}")


# ============================================================================ 4 Graph
class GraphPage(Page):
    title = "Dependency Graph"
    subtitle = ("Edges point from dependant to dependency. Solid = confirmed (e.g. signature verified), dashed = "
                "inferred, dotted = unknown. Every edge links to the evidence behind it.")

    def __init__(self, app):
        super().__init__(app)
        bar = QHBoxLayout()
        self.conf_only = QCheckBox("Confirmed edges only")
        self.conf_only.toggled.connect(lambda *_: self.refresh())
        self.hide_demo = QCheckBox("Hide demonstration data")
        self.hide_demo.toggled.connect(lambda *_: self.refresh())
        bar.addWidget(self.conf_only)
        bar.addWidget(self.hide_demo)
        bar.addStretch(1)
        for txt, c in (("critical/high", SEV["high"]), ("medium", SEV["medium"]), ("low/info", SEV["low"]),
                       ("no open findings", "#3b4a66")):
            lg = QLabel(f"<span style='color:{c}'>●</span> {txt}")
            bar.addWidget(lg)
        bar.addWidget(label("   pink outline = DEMO", "muted"))
        self.body.addLayout(bar)
        sp = QSplitter(Qt.Horizontal)
        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.Antialiasing)
        self.view.setDragMode(QGraphicsView.ScrollHandDrag)
        self.view.setStyleSheet(f"background:{PANEL}; border:1px solid {BORDER}; border-radius:8px;")
        self.view.wheelEvent = self._wheel
        sp.addWidget(self.view)
        right = QTabWidget()
        self.info = json_view()
        self.imp = make_table(["Dependant", "Kind", "Path confidence"])
        self.blk = make_table(["Blocked", "By", "Confidence"])
        right.addTab(self.info, "Node")
        right.addTab(self.imp, "Impact (who depends on it)")
        right.addTab(self.blk, "Migration blockers")
        sp.addWidget(right)
        sp.setSizes([820, 420])
        self.body.addWidget(sp, 1)
        self.G = None

    def _wheel(self, ev):
        f = 1.15 if ev.angleDelta().y() > 0 else 1 / 1.15
        self.view.scale(f, f)

    def refresh(self):
        super().refresh()
        from ..analysis.graph import build_graph, layout, migration_blockers
        G = build_graph(self.store, include_demo=not self.hide_demo.isChecked())
        if self.conf_only.isChecked():
            G.remove_edges_from([(u, v) for u, v, d in G.edges(data=True) if d["confidence"] != "confirmed"])
        self.G = G
        self.scene.clear()
        pos = layout(G)
        S = 1100
        col = lambda w: SEV.get(w) if w in ("critical", "high", "medium") else (SEV["low"] if w in ("low", "info") else "#3b4a66")
        styles = dict(confirmed=Qt.SolidLine, inferred=Qt.DashLine, unknown=Qt.DotLine)
        for u, v, d in G.edges(data=True):
            (x1, y1), (x2, y2) = pos[u], pos[v]
            ln = QGraphicsLineItem(x1 * S, y1 * S, x2 * S, y2 * S)
            pen = QPen(QColor(CONF.get(d["confidence"], MUTED)))
            pen.setWidthF(1.3)
            pen.setStyle(styles.get(d["confidence"], Qt.DotLine))
            ln.setPen(pen)
            ln.setToolTip(f"{u} → {v}\n{d['rel']} ({d['confidence']})\nevidence {d['evidence']}\n{d['rationale']}")
            ln.setZValue(0)
            self.scene.addItem(ln)
            # arrowhead
            ang = math.atan2(y2 - y1, x2 - x1)
            hx, hy = x2 * S - 11 * math.cos(ang), y2 * S - 11 * math.sin(ang)
            for da in (0.4, -0.4):
                a = QGraphicsLineItem(hx, hy, hx - 8 * math.cos(ang + da), hy - 8 * math.sin(ang + da))
                a.setPen(pen)
                self.scene.addItem(a)
        for n, d in G.nodes(data=True):
            x, y = pos[n]
            r = 9 + min(10, 2 * len(d["findings"]))
            e = QGraphicsEllipseItem(x * S - r, y * S - r, 2 * r, 2 * r)
            e.setBrush(QBrush(QColor(col(d["worst"]))))
            e.setPen(QPen(QColor("#ffb4b4") if d["is_demo"] else QColor(BORDER), 1.2))
            e.setToolTip(f"{d['name']}\n{n}\nkind: {d['kind']}\nopen findings: {len(d['findings'])}"
                         + ("\nDEMO" if d["is_demo"] else ""))
            e.setData(0, n)
            e.setFlag(QGraphicsEllipseItem.ItemIsSelectable, True)
            e.setZValue(2)
            self.scene.addItem(e)
            t = QGraphicsSimpleTextItem(d["name"][:34])
            t.setBrush(QBrush(QColor(MUTED)))
            f = QFont()
            f.setPointSize(8)
            t.setFont(f)
            t.setPos(x * S + r + 2, y * S - 7)
            t.setZValue(3)
            self.scene.addItem(t)
        self.scene.selectionChanged.connect(self.pick)
        self.view.setSceneRect(self.scene.itemsBoundingRect().adjusted(-40, -40, 40, 40))
        self.view.fitInView(self.scene.sceneRect(), Qt.KeepAspectRatio)
        fill_table(self.blk, migration_blockers(G), ["blocked_name", "blocker_name", "confidence"], dict(confidence=CONF))
        self.app.status(f"Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")

    def pick(self):
        try:
            sel = self.scene.selectedItems()
        except RuntimeError:
            return
        if not sel or self.G is None:
            return
        n = sel[0].data(0)
        if n is None:
            return
        from ..analysis.graph import impact_of
        d = self.G.nodes[n]
        out = [dict(dst=v, **dd) for _, v, dd in self.G.out_edges(n, data=True)]
        self.info.setPlainText(json.dumps(dict(id=n, name=d["name"], kind=d["kind"], demo=d["is_demo"],
                                               open_findings=[f["id"] + " " + f["severity"] + " " + f["rule_id"] for f in d["findings"]],
                                               depends_on=out), indent=2, default=str))
        imp = impact_of(self.G, n)
        fill_table(self.imp, [dict(name=self.G.nodes[k]["name"], kind=self.G.nodes[k]["kind"], conf=c) for k, c in imp.items()],
                   ["name", "kind", "conf"], dict(conf=CONF))


# ============================================================================ 5 Verification Lab
class VerificationLab(Page):
    title = "Verification Lab"
    subtitle = ("Check integrity (audit chain, signed report manifests) and verify remediation by re-scanning the "
                "recorded scope. A finding becomes 'verified_fixed' only when a re-scan no longer observes it.")

    def __init__(self, app):
        super().__init__(app)
        row = QHBoxLayout()
        c1 = Card("Audit log hash chain")
        self.chain = label("", wrap=True)
        b = QPushButton("Verify audit chain")
        b.clicked.connect(self.check_chain)
        c1.lay.addWidget(self.chain)
        c1.lay.addWidget(b)
        c2 = Card("Signed report manifest")
        self.man = label("Select a manifest.json produced by Reports.", "muted", wrap=True)
        b2 = QPushButton("Verify manifest…")
        b2.clicked.connect(self.check_manifest)
        c2.lay.addWidget(self.man)
        c2.lay.addWidget(b2)
        c3 = Card("Remediation re-test")
        self.scan = QComboBox()
        b3 = QPushButton("Re-scan selected scope")
        b3.setObjectName("primary")
        b3.clicked.connect(self.rescan)
        c3.lay.addWidget(label("Re-runs a completed scan's recorded scope under a new authorisation entry.", "muted", wrap=True))
        c3.lay.addWidget(self.scan)
        c3.lay.addWidget(b3)
        for c in (c1, c2, c3):
            row.addWidget(c, 1)
        self.body.addLayout(row)
        self.out = json_view()
        c4 = Card("Verification history (from the audit log)")
        self.hist = make_table(["Seq", "Time", "Actor", "Action", "Finding", "Details"])
        c4.lay.addWidget(self.hist)
        sp = QSplitter(Qt.Vertical)
        sp.addWidget(c4)
        sp.addWidget(self.out)
        self.body.addWidget(sp, 1)
        from ..evidence.integrity import LIMITS
        self.body.addWidget(label("What a valid signature means: " + LIMITS, "muted", wrap=True))

    def refresh(self):
        super().refresh()
        self.check_chain()
        self.scan.clear()
        for s in self.store.query("SELECT id, ts_start, scope, is_demo FROM scans WHERE status='completed' ORDER BY ts_start DESC"):
            sc = J(s["scope"])
            self.scan.addItem(f"{s['id']}  {s['ts_start'][:19]}  {'DEMO ' if s['is_demo'] else ''}{len(sc.get('paths', []))} paths",
                              s["id"])
        rows = self.store.query("SELECT seq, ts, actor, action, object_id, details FROM audit_log WHERE action LIKE 'finding.%' "
                                "ORDER BY seq DESC LIMIT 300")
        fill_table(self.hist, rows, ["seq", "ts", "actor", "action", "object_id", "details"])

    def check_chain(self):
        ch = self.store.verify_audit_chain()
        self.chain.setText(("INTACT" if ch["ok"] else f"BROKEN at row {ch['first_bad_seq']}") +
                           f" — {ch['rows']} rows, head {ch['head'][:24]}…\nDetects edits and deletions inside the chain. "
                           "Truncating the newest rows is detected only if you compare against an exported head.")
        self.chain.setStyleSheet(f"color:{'#30a46c' if ch['ok'] else SEV['critical']};")

    def check_manifest(self):
        p, _ = QFileDialog.getOpenFileName(self, "Manifest", str(reports_dir()), "manifest (*.json)")
        if not p:
            return
        from ..evidence.integrity import verify_manifest
        r = verify_manifest(p)
        self.out.setPlainText(json.dumps(r, indent=2))
        ok = r.get("signature_valid") and all(f["status"] == "ok" for f in r["files"])
        self.man.setText(("VALID — files unchanged since signing" if ok else "NOT VALID — see details") +
                         " (signing key embedded in the manifest: proves consistency, not origin, unless you supply a trusted key).")
        self.man.setStyleSheet(f"color:{'#30a46c' if ok else SEV['critical']};")

    def rescan(self):
        sid = self.scan.currentData()
        if not sid:
            return
        s = self.store.query("SELECT * FROM scans WHERE id=?", (sid,))[0]
        sc = J(s["scope"])
        if QMessageBox.question(self, "Re-scan", f"Re-scan this scope?\n\n{json.dumps(sc, indent=1)}") != QMessageBox.Yes:
            return
        from ..discovery.engine import run_discovery
        eps = [(e.rpartition(":")[0], int(e.rpartition(":")[2])) for e in sc.get("endpoints", [])]
        auth = self.store.query("SELECT statement FROM authorisations WHERE id=?", (s["authorisation_id"],))
        st = "Re-test of scan " + sid + ". Original authorisation: " + (auth[0]["statement"] if auth else "?")
        if s["is_demo"]:
            from ..demo.dataset import DEMO_LIBRARIES
        self.run_bg(self._rescan, self._done, sid, sc, eps, st, bool(s["is_demo"]))

    def _rescan(self, sid, sc, eps, st, demo):
        from ..discovery.engine import run_discovery, ingest, evaluate
        before = {r["id"]: r["verification"] for r in self.store.query("SELECT id, verification FROM findings")}
        nsid, summ = run_discovery(self.store, self.store.actor, st, paths=sc.get("paths", []), endpoints=eps,
                                   include_libraries=sc.get("libraries", False) and not demo, is_demo=demo)
        if demo:
            from ..demo.dataset import DEMO_LIBRARIES
            ingest(self.store, nsid, dict(libraries=DEMO_LIBRARIES, host_label="demo host (synthetic)"), is_demo=True)
            evaluate(self.store, nsid, is_demo=True)
        after = {r["id"]: r["verification"] for r in self.store.query("SELECT id, verification FROM findings")}
        changed = {k: [before.get(k), v] for k, v in after.items() if before.get(k) != v}
        return dict(new_scan=nsid, summary=summ, status_changes=changed)

    def _done(self, r):
        self.out.setPlainText(json.dumps(r, indent=2, default=str))
        self.app.refresh_all()


# ============================================================================ 6 Research Lab
class ResearchLab(Page):
    title = "Research Laboratory"
    subtitle = ("Factoring and lattice experiments on generated test moduli. Each record is labelled measured, "
                "theoretical, heuristic or unverified. Nothing here bears on the security of RSA-2048.")

    def __init__(self, app):
        super().__init__(app)
        row = QHBoxLayout()
        c1 = Card("Modulus analysis (bounded weak-key checks)")
        self.nin = QLineEdit()
        self.nin.setPlaceholderText("decimal modulus N")
        b = QPushButton("Analyse")
        b.clicked.connect(self.analyse)
        c1.lay.addWidget(self.nin)
        c1.lay.addWidget(b)
        c2 = Card("Factoring experiment")
        self.method = QComboBox()
        self.method.addItems(["siqs", "gnfs (line sieve)", "gnfs (lattice sieve)", "ecm", "rho"])
        self.bits = QSpinBox()
        self.bits.setRange(32, 160)
        self.bits.setSingleStep(8)
        self.bits.setValue(80)
        b2 = QPushButton("Generate balanced N and run")
        b2.setObjectName("primary")
        b2.clicked.connect(self.factor)
        c2.lay.addWidget(hbox(label("Method"), self.method, label("bits"), self.bits))
        c2.lay.addWidget(b2)
        c3 = Card("Other")
        b3 = QPushButton("Smoothness: Hildebrand–Tenenbaum vs exact count")
        b3.clicked.connect(self.smooth)
        b4 = QPushButton("LLL vs BKZ on Schnorr lattice (small, Phase 3 control)")
        b4.clicked.connect(self.lattice)
        b5 = QPushButton("Import Phase 1–4 research history")
        b5.clicked.connect(self.history)
        for x in (b3, b4, b5):
            c3.lay.addWidget(x)
        for c in (c1, c2, c3):
            row.addWidget(c, 1)
        self.body.addLayout(row)
        sp = QSplitter(Qt.Vertical)
        self.t = make_table(["Id", "Time", "Kind", "Claim", "Status", "Verified", "Wall s", "Summary"])
        self.t.itemSelectionChanged.connect(self.detail)
        sp.addWidget(self.t)
        self.dv = json_view()
        sp.addWidget(self.dv)
        sp.setSizes([380, 220])
        self.body.addWidget(sp, 1)

    def refresh(self):
        super().refresh()
        rows = self.store.query("SELECT id, ts, kind, claim_type, status, verified, wall_s, summary, params, result FROM experiments ORDER BY ts DESC")
        for r in rows:
            r["verified"] = {1: "yes", 0: "no", None: "—"}[r["verified"]]
            r["wall_s"] = f"{r['wall_s']:.2f}" if r["wall_s"] is not None else ""
        fill_table(self.t, rows, ["id", "ts", "kind", "claim_type", "status", "verified", "wall_s", "summary"],
                   dict(claim_type=CLAIM))

    def detail(self):
        it = self.t.selectedItems()
        if it:
            r = dict(it[0].data(Qt.UserRole))
            r["params"], r["result"] = J(r["params"]), J(r["result"])
            self.dv.setPlainText(json.dumps(r, indent=2, default=str)[:300000])

    def analyse(self):
        try:
            N = int(self.nin.text().strip())
        except ValueError:
            return
        from .. research.lab import analyse_modulus

        def job():
            r = analyse_modulus(N)
            from ..core.models import ClaimType
            self.store.add_experiment("modulus.analysis", dict(N=str(N)), "ok", ClaimType.MEASURED.value,
                                      f"bounded weak-key checks on a {N.bit_length()}-bit N", r,
                                      verified=any(c.get("verified") for c in r["checks"]) or None, wall_s=r.get("wall_s"))
            return r
        self.run_bg(job, lambda r: (self.dv.setPlainText(json.dumps(r, indent=2)), self.app.refresh_all()))

    def factor(self):
        from ..research.lab import run_factoring
        from rsalab.keygen import challenge
        bits = self.bits.value() + (self.bits.value() % 2)
        m = self.method.currentText()
        N = challenge(bits)
        kw = {}
        if m.startswith("gnfs"):
            kw["sieve"] = "lattice" if "lattice" in m else "line"
            m = "gnfs"
        self.run_bg(run_factoring, lambda r: (self.dv.setPlainText(r[2]), self.app.refresh_all()), self.store, N, m, **kw)

    def smooth(self):
        from ..research.lab import smoothness_check
        self.run_bg(smoothness_check, lambda r: self.app.refresh_all(), self.store)

    def lattice(self):
        from ..research.lab import lattice_comparison
        self.run_bg(lattice_comparison, lambda r: self.app.refresh_all(), self.store, 40, 24, 1)

    def history(self):
        from ..research.lab import import_research_history
        self.run_bg(import_research_history, lambda n: (self.app.status(f"imported {n} records"), self.app.refresh_all()), self.store)


# ============================================================================ 7 GNFS Workbench
class GNFSWorkbench(Page):
    title = "GNFS Workbench"
    subtitle = ("A teaching-scale General Number Field Sieve (Pollard, Lenstra et al., 1990s — not new) with every "
                "stage instrumented, benchmarked against SIQS on identical moduli. Production tools: CADO-NFS, msieve.")

    def __init__(self, app):
        super().__init__(app)
        row = QHBoxLayout()
        c = Card("Run")
        self.bits = QSpinBox()
        self.bits.setRange(48, 140)
        self.bits.setSingleStep(8)
        self.bits.setValue(64)
        self.sieve = QComboBox()
        self.sieve.addItems(["line", "lattice"])
        self.la = QComboBox()
        self.la.addItems(["gauss", "wiedemann"])
        self.nin = QLineEdit()
        self.nin.setPlaceholderText("optional: your own N (else a balanced N is generated)")
        b = QPushButton("Run GNFS")
        b.setObjectName("primary")
        b.clicked.connect(self.run)
        c.lay.addWidget(hbox(label("bits"), self.bits, label("sieve"), self.sieve, label("linear algebra"), self.la))
        c.lay.addWidget(self.nin)
        c.lay.addWidget(b)
        self.log = json_view()
        self.log.setFixedHeight(120)
        c.lay.addWidget(self.log)
        row.addWidget(c, 2)
        c2 = Card("Stage times of the last run")
        self.cv, self.fig = mpl_canvas(4, 2.4)
        c2.lay.addWidget(self.cv)
        ax = self.fig.add_subplot(111)
        style_ax(ax)
        ax.text(0.5, 0.5, "run GNFS to see per-stage times", transform=ax.transAxes, ha="center", color=MUTED)
        row.addWidget(c2, 2)
        self.body.addLayout(row)
        c3 = Card("Benchmark: GNFS vs SIQS on identical moduli (data/phase4/gnfs_vs_siqs.csv)")
        h = QHBoxLayout()
        self.bt = make_table(["Bits", "Key", "Method", "Status", "Verified", "Total s", "Sieve s", "LA s", "Relations", "Matrix", "Peak KB"])
        h.addWidget(self.bt, 3)
        self.cv2, self.fig2 = mpl_canvas(4, 3)
        h.addWidget(self.cv2, 2)
        c3.lay.addLayout(h)
        self.body.addWidget(c3, 1)

    def refresh(self):
        super().refresh()
        p = os.path.join(REPO, "data", "phase4", "gnfs_vs_siqs.csv")
        rows = list(csv.DictReader(open(p))) if os.path.exists(p) else []
        for r in rows:
            r["mx"] = f"{r.get('matrix_rows')}×{r.get('matrix_cols')}"
            for k in ("total_s", "sieve_s", "linalg_s"):
                try:
                    r[k] = f"{float(r[k]):.2f}"
                except Exception:
                    pass
        fill_table(self.bt, rows, ["bits", "key", "method", "status", "verified", "total_s", "sieve_s", "linalg_s",
                                   "relations", "mx", "peak_py_kb"])
        ax = self.fig2.clear() or self.fig2.add_subplot(111)
        style_ax(ax)
        cols = {"SIQS": "#30a46c", "GNFS-line": ACCENT, "GNFS-lattice": "#f5a524"}
        tout = False
        for m, c in cols.items():
            mine = [r for r in rows if r["method"] == m]
            ok = sorted((int(r["bits"]), float(r["total_s"])) for r in mine if r["status"] == "ok")
            to = [(int(r["bits"]), float(r["total_s"])) for r in mine if r["status"] != "ok"]
            if ok:
                ax.semilogy([x for x, _ in ok], [y for _, y in ok], "o", color=c, ms=3, alpha=0.6)
                # median line only over sizes where every key finished (a timeout makes the median censored)
                xs = sorted(set(int(r["bits"]) for r in mine))
                full = [x for x in xs if all(r["status"] == "ok" for r in mine if int(r["bits"]) == x)]
                med = [sorted(y for x2, y in ok if x2 == x)[len([1 for x2, _ in ok if x2 == x]) // 2] for x in full]
                ax.semilogy(full, med, "-", color=c, label=f"{m} (dots: keys; line: median)", lw=1.5)
            if to:
                tout = True
                ax.semilogy([x for x, _ in to], [y for _, y in to], "x", color=c, ms=7, mew=1.6)
        if tout:
            ax.plot([], [], "x", color=MUTED, label="stopped at time limit (lower bound)")
        ax.set_xlabel("modulus bits")
        ax.set_ylabel("wall time, s (log)")
        if rows:
            ax.legend(frameon=False, labelcolor=TEXT, fontsize=8)
        else:
            ax.text(0.5, 0.5, "benchmark not run yet", transform=ax.transAxes, ha="center", color=MUTED)
        self.fig2.tight_layout()
        self.cv2.draw()

    def run(self):
        from ..research.lab import run_factoring
        from rsalab.keygen import challenge
        t = self.nin.text().strip()
        N = int(t) if t.isdigit() else challenge(self.bits.value() + self.bits.value() % 2)
        self.log.setPlainText(f"N = {N} ({N.bit_length()} bits)\nrunning… (64-bit ≈ seconds; 96-bit+ ≈ minutes)")
        self.run_bg(run_factoring, self.done, self.store, N, "gnfs", sieve=self.sieve.currentText(),
                    linalg=self.la.currentText())

    def done(self, r):
        eid, ok, summary, st = r
        self.log.appendPlainText(summary + "\n" + json.dumps(dict(matrix=st.get("matrix"), filter=st.get("filter_stats"),
                                                                 poly=st.get("poly")), default=str))
        T = st.get("times", {})
        ax = self.fig.clear() or self.fig.add_subplot(111)
        style_ax(ax)
        ks = [k for k in T if k != "total_s"]
        ax.barh([k.replace("_s", "") for k in ks][::-1], [T[k] for k in ks][::-1], color=ACCENT)
        ax.set_xlabel("seconds")
        self.fig.tight_layout()
        self.cv.draw()
        self.app.refresh_all()


# ============================================================================ 8 Assurance evidence
class Evidence(Page):
    title = "Assurance Evidence"
    subtitle = ("Raw observations with SHA-256 digests, the authorisation and scope for every scan, and the hash-"
                "chained audit log. Digests show records are unchanged; they do not prove an observation was true.")

    def __init__(self, app):
        super().__init__(app)
        tabs = QTabWidget()
        self.ev = make_table(["Id", "Time", "Method", "Source", "SHA-256", "Data"])
        self.sc = make_table(["Scan", "Start", "End", "Status", "Authorisation", "Operator", "Statement", "Data"])
        self.au = make_table(["Seq", "Time", "Actor", "Action", "Type", "Object", "Hash"])
        self.ev.itemSelectionChanged.connect(self.detail)
        sp = QSplitter(Qt.Vertical)
        sp.addWidget(self.ev)
        self.dv = json_view()
        sp.addWidget(self.dv)
        tabs.addTab(sp, "Evidence")
        tabs.addTab(self.sc, "Scans and authorisations")
        tabs.addTab(self.au, "Audit log")
        self.body.addWidget(tabs, 1)

    def refresh(self):
        super().refresh()
        fill_table(self.ev, demo_tag(self.store.query("SELECT id, ts, method, source, sha256, observation, is_demo FROM evidence ORDER BY ts DESC LIMIT 5000")),
                   ["id", "ts", "method", "source", "sha256", "data"])
        fill_table(self.sc, demo_tag(self.store.query(
            "SELECT s.id, s.ts_start, s.ts_end, s.status, s.authorisation_id, a.operator, a.statement, s.is_demo FROM scans s "
            "LEFT JOIN authorisations a ON a.id=s.authorisation_id ORDER BY s.ts_start DESC")),
            ["id", "ts_start", "ts_end", "status", "authorisation_id", "operator", "statement", "data"])
        fill_table(self.au, self.store.query("SELECT seq, ts, actor, action, object_type, object_id, hash FROM audit_log ORDER BY seq DESC LIMIT 5000"),
                   ["seq", "ts", "actor", "action", "object_type", "object_id", "hash"])

    def detail(self):
        it = self.ev.selectedItems()
        if it:
            r = dict(it[0].data(Qt.UserRole))
            r["observation"] = J(r["observation"])
            self.dv.setPlainText(json.dumps(r, indent=2, default=str))


# ============================================================================ 9 Reports
class Reports(Page):
    title = "Reports"
    subtitle = "Export the assessment as JSON, CSV, PDF and a CycloneDX 1.6 CBOM, with an Ed25519-signed manifest of file digests."

    def __init__(self, app):
        super().__init__(app)
        c = Card("New export")
        self.ttl = QLineEdit("AEGIS cryptographic assessment")
        self.demo = QCheckBox("Include demonstration data (watermarked DEMO in every format)")
        self.demo.setChecked(True)
        self.fj, self.fc, self.fp, self.fb = QCheckBox("JSON"), QCheckBox("CSV"), QCheckBox("PDF"), QCheckBox("CycloneDX CBOM")
        for x in (self.fj, self.fc, self.fp, self.fb):
            x.setChecked(True)
        b = QPushButton("Export and sign")
        b.setObjectName("primary")
        b.clicked.connect(self.export)
        c.lay.addWidget(hbox(label("Title"), self.ttl))
        c.lay.addWidget(hbox(self.fj, self.fc, self.fp, self.fb, self.demo, "stretch", b))
        self.body.addWidget(c)
        self.t = make_table(["Id", "Time", "Format", "Path", "SHA-256"])
        self.body.addWidget(self.t, 1)
        h = hbox(QPushButton("Open folder"), QPushButton("Verify selected"), "stretch")
        bs = h.findChildren(QPushButton)
        bs[0].clicked.connect(lambda: self._open(reports_dir()))
        bs[1].clicked.connect(self.verify)
        self.body.addWidget(h)
        self.out = json_view()
        self.out.setFixedHeight(160)
        self.body.addWidget(self.out)

    def refresh(self):
        super().refresh()
        fill_table(self.t, self.store.query("SELECT id, ts, format, path, sha256 FROM reports ORDER BY ts DESC"),
                   ["id", "ts", "format", "path", "sha256"])

    def export(self):
        from ..evidence.export import export_assessment
        f = tuple(x for x, cb in (("json", self.fj), ("csv", self.fc), ("pdf", self.fp), ("cbom", self.fb)) if cb.isChecked())
        self.run_bg(export_assessment, lambda r: (self.out.setPlainText(f"Exported to {r[0]}\n" + json.dumps(r[1], indent=1, default=str)[:4000]),
                                                  self.app.refresh_all()),
                    self.store, self.ttl.text(), None, self.demo.isChecked(), f)

    def verify(self):
        it = self.t.selectedItems()
        if not it:
            return
        p = it[0].data(Qt.UserRole)["path"]
        m = p if p.endswith("manifest.json") else os.path.join(os.path.dirname(p), "manifest.json")
        from ..evidence.integrity import verify_manifest
        self.out.setPlainText(json.dumps(verify_manifest(m), indent=2))

    def _open(self, p):
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))


# ============================================================================ 10 Settings
class Settings(Page):
    title = "Settings"
    subtitle = "Local, offline configuration. AEGIS makes no network connections except authorised TLS probes you request."

    def __init__(self, app):
        super().__init__(app)
        c = Card("Installation")
        self.info = json_view()
        c.lay.addWidget(self.info)
        self.actor = QLineEdit(self.store.actor)
        b = QPushButton("Save operator name")
        b.clicked.connect(self.save)
        c.lay.addWidget(hbox(label("Operator name recorded in the audit log"), self.actor, b))
        self.body.addWidget(c, 1)
        c2 = Card("Demonstration data")
        b2 = QPushButton("Remove all demonstration data")
        b2.clicked.connect(self.clear_demo)
        c2.lay.addWidget(label("Demo rows are synthetic ('Example Ltd (DEMO)'); removal is recorded in the audit log.", "muted"))
        c2.lay.addWidget(b2)
        self.body.addWidget(c2)
        c3 = Card("Status of this software")
        c3.lay.addWidget(label("AEGIS is a research prototype. It holds no certification, accreditation or government "
                               "approval (e.g. no NCSC Assured Service, CAPS, Common Criteria or FIPS 140 validation). "
                               "Its standards mapping is informational and has not been independently assessed.", wrap=True))
        self.body.addWidget(c3)

    def refresh(self):
        super().refresh()
        from .. import __version__
        from ..core.paths import platform_info
        from ..evidence.integrity import public_key_pem
        import hashlib
        pk = public_key_pem()
        self.info.setPlainText(json.dumps(dict(version=__version__, data_dir=str(data_dir()), database=str(self.store.path),
                                               reports=str(reports_dir()), platform=platform_info(),
                                               signing_key_sha256=hashlib.sha256(pk.encode()).hexdigest(),
                                               signing_public_key=pk, schema=self.store.get_meta("schema_version"),
                                               created=self.store.get_meta("created")), indent=2))

    def save(self):
        self.store.actor = self.actor.text().strip() or "local-user"
        self.store.set_meta("actor", self.store.actor)
        self.store.audit("settings.actor", "meta", "actor", dict(actor=self.store.actor))

    def clear_demo(self):
        if QMessageBox.question(self, "Remove demo data", "Delete every demonstration row?") == QMessageBox.Yes:
            from ..demo.dataset import clear_demo
            clear_demo(self.store)
            self.app.refresh_all()


PAGES = [Dashboard, Estate, Exposure, GraphPage, VerificationLab, ResearchLab, GNFSWorkbench, Evidence, Reports, Settings]
