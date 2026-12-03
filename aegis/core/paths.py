"""Cross-platform locations (no third-party dependency). Override with AEGIS_HOME."""
import os
import sys
import platform
from pathlib import Path


def data_dir() -> Path:
    env = os.environ.get("AEGIS_HOME")
    if env:
        p = Path(env)
    elif sys.platform.startswith("win"):
        p = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "AEGIS"
    elif sys.platform == "darwin":
        p = Path.home() / "Library" / "Application Support" / "AEGIS"
    else:
        p = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "aegis"
    p.mkdir(parents=True, exist_ok=True)
    return p


def default_db() -> Path:
    return data_dir() / "aegis.sqlite3"


def reports_dir() -> Path:
    p = data_dir() / "reports"
    p.mkdir(exist_ok=True)
    return p


def platform_info() -> dict:
    return dict(system=platform.system(), release=platform.release(), version=platform.version(),
                machine=platform.machine(), python=platform.python_version(), node_hash=_node_hash())


def _node_hash() -> str:
    """Hostname is personal-ish data; store only a salted hash by default (data minimisation)."""
    import hashlib
    return hashlib.sha256(("aegis:" + platform.node()).encode()).hexdigest()[:16]
