import os, sys, tempfile
import pytest
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "SOURCE")]
os.environ["AEGIS_HOME"] = tempfile.mkdtemp(prefix="aegis_test_home_")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def store(tmp_path):
    from aegis.core.db import Store
    s = Store(tmp_path / "t.sqlite3", actor="pytest")
    yield s
    s.close()


@pytest.fixture(scope="session")
def demo(tmp_path_factory):
    from aegis.core.db import Store
    from aegis.demo.dataset import load_demo
    d = tmp_path_factory.mktemp("demo")
    s = Store(d / "demo.sqlite3", actor="pytest")
    sid, summary = load_demo(s, d / "estate")
    return s, d / "estate", summary
