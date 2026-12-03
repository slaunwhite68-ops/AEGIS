import json, os, subprocess, sys
import pytest
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def test_gui_all_pages_render(demo):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from aegis.ui.common import QSS
    from aegis.ui.app import MainWindow
    s, _, _ = demo
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(QSS)
    w = MainWindow(s)
    w.show()
    for i in range(len(w.pages)):
        w.nav.setCurrentRow(i)
        app.processEvents()
        assert w.stack.currentIndex() == i
    assert w.pages[0].k["assets"].value.text() == str(s.scalar("SELECT COUNT(*) FROM assets"))
    assert not w.pages[0].demo_badge.isHidden()
    w.close()


def test_cli_demo_report_verify(tmp_path):
    env = dict(os.environ, AEGIS_HOME=str(tmp_path), PYTHONPATH=os.pathsep.join([ROOT, os.path.join(ROOT, "SOURCE")]))
    run = lambda *a: subprocess.run([sys.executable, "-m", "aegis", "--db", str(tmp_path / "c.sqlite3"), *a], cwd=ROOT,
                                    env=env, capture_output=True, text=True, timeout=300)
    r = run("demo", "load")
    assert r.returncode == 0, r.stderr
    r = run("report", "--out", str(tmp_path / "rep"))
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)["directory"]
    r = run("verify", os.path.join(d, "manifest.json"))
    v = json.loads(r.stdout)
    assert v["signature_valid"] and all(f["status"] == "ok" for f in v["files"])
    r = run("verify")
    assert json.loads(r.stdout)["ok"]
