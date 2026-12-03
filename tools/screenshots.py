"""Render every AEGIS page offscreen against a store and save PNG screenshots (used for docs and the GUI smoke test)."""
import os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "SOURCE")]
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "aegis", "screenshots")
os.makedirs(out, exist_ok=True)
os.environ.setdefault("AEGIS_HOME", tempfile.mkdtemp(prefix="aegis_shot_"))
from PySide6.QtWidgets import QApplication
from aegis.ui.common import QSS
from aegis.ui.app import MainWindow
from aegis.core.db import Store
from aegis.core.paths import data_dir
from aegis.demo.dataset import load_demo
from aegis.research.lab import import_research_history
from aegis.evidence.export import export_assessment
app = QApplication(sys.argv); app.setStyleSheet(QSS)
s = Store(); s.actor = "screenshot-bot"
load_demo(s, data_dir() / "demo_estate"); import_research_history(s); export_assessment(s)
w = MainWindow(s); w.resize(1600, 960); w.show()
for i, p in enumerate(w.pages):
    w.nav.setCurrentRow(i); app.processEvents(); app.processEvents()
    if p.title == "Dependency Graph":
        for it in p.scene.items():
            if it.data(0) and "openssl_1.1.1w" in str(it.data(0)).lower().replace(" ", "_"):
                it.setSelected(True); break
        p.findChildren(type(p).__mro__[0].__mro__[0])  # no-op
        from PySide6.QtWidgets import QTabWidget
        p.findChildren(QTabWidget)[0].setCurrentIndex(1); app.processEvents()
    if p.title in ("Cryptographic Estate", "Exposure and Migration", "Research Laboratory"):
        from PySide6.QtWidgets import QTableWidget
        t = p.findChildren(QTableWidget)[0]
        if t.rowCount(): t.selectRow(0); app.processEvents()
    fn = os.path.join(out, f"{i+1:02d}_{p.title.lower().replace(' ', '_')}.png")
    w.grab().save(fn); print("saved", fn)
print("audit", s.verify_audit_chain()["ok"])
