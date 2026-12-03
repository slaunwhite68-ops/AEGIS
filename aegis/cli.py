"""AEGIS command line. `python -m aegis` with no arguments starts the desktop application."""
import argparse
import json
import os
import sys

from . import __version__


def _store(a):
    from .core.db import Store
    s = Store(a.db)
    s.actor = a.actor or s.get_meta("actor", None) or os.environ.get("USERNAME") or os.environ.get("USER") or "cli"
    return s


def main(argv=None):
    p = argparse.ArgumentParser(prog="aegis", description="AEGIS cryptographic research, intelligence and assurance (research prototype)")
    p.add_argument("--db", help="SQLite store (default: per-user data directory; AEGIS_HOME overrides)")
    p.add_argument("--actor", help="operator name recorded in the audit log")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("gui", help="start the desktop application")
    d = sub.add_parser("discover", help="authorised read-only discovery")
    d.add_argument("--authorisation", required=True, help="authorisation statement (stored in the audit log)")
    d.add_argument("--path", action="append", default=[])
    d.add_argument("--endpoint", action="append", default=[], help="host:port (authorised targets only)")
    d.add_argument("--no-libraries", action="store_true")
    d.add_argument("--windows-stores", action="store_true")
    sub.add_parser("findings", help="list findings as JSON")
    pl = sub.add_parser("plan", help="PQC migration plan")
    pl.add_argument("--crqc-year", type=int, default=2035)
    r = sub.add_parser("report", help="export JSON/CSV/PDF with signed manifest")
    r.add_argument("--out")
    r.add_argument("--no-demo", action="store_true")
    v = sub.add_parser("verify", help="verify a report manifest, or the audit chain")
    v.add_argument("manifest", nargs="?")
    v.add_argument("--trusted-key", help="PEM file of the expected signing public key")
    dm = sub.add_parser("demo", help="load or clear the synthetic demonstration estate")
    dm.add_argument("action", choices=["load", "clear"])
    g = sub.add_parser("gnfs", help="run the instrumented GNFS")
    g.add_argument("--bits", type=int, default=64)
    g.add_argument("--n", help="modulus (decimal)")
    g.add_argument("--sieve", choices=["line", "lattice"], default="line")
    g.add_argument("--linalg", choices=["gauss", "wiedemann"], default="gauss")
    rs = sub.add_parser("research", help="factoring experiment or history import")
    rs.add_argument("action", choices=["siqs", "ecm", "rho", "analyse", "import-history", "smoothness"])
    rs.add_argument("--bits", type=int, default=80)
    rs.add_argument("--n")
    a = p.parse_args(argv)
    if a.cmd in (None, "gui"):
        from .ui.app import main as gui
        return gui(db=a.db)
    s = _store(a)
    out = None
    if a.cmd == "discover":
        from .discovery.engine import run_discovery
        eps = [(e.rpartition(":")[0], int(e.rpartition(":")[2])) for e in a.endpoint]
        sid, out = run_discovery(s, s.actor, a.authorisation, paths=a.path, endpoints=eps,
                                 include_libraries=not a.no_libraries, include_windows_stores=a.windows_stores,
                                 progress=lambda m: print("…", m, file=sys.stderr))
        out = dict(scan=sid, **out)
    elif a.cmd == "findings":
        out = s.query("SELECT * FROM findings ORDER BY severity")
    elif a.cmd == "plan":
        from .analysis.pqc import plan
        items, summ = plan(s, crqc_year=a.crqc_year)
        out = dict(summary=summ, items=items)
    elif a.cmd == "report":
        from .evidence.export import export_assessment
        d_, man = export_assessment(s, out_dir=a.out, include_demo=not a.no_demo)
        out = dict(directory=str(d_), files=[f["name"] for f in man["manifest"]["files"]] if "manifest" in man else man)
    elif a.cmd == "verify":
        if a.manifest:
            from .evidence.integrity import verify_manifest
            key = open(a.trusted_key).read() if a.trusted_key else None
            out = verify_manifest(a.manifest, key)
        else:
            out = s.verify_audit_chain()
    elif a.cmd == "demo":
        from .demo.dataset import load_demo, clear_demo
        from .core.paths import data_dir
        if a.action == "load":
            sid, out = load_demo(s, data_dir() / "demo_estate")
        else:
            clear_demo(s)
            out = "demo data removed"
    elif a.cmd == "gnfs":
        from .research.lab import run_factoring
        from rsalab.keygen import challenge
        N = int(a.n) if a.n else challenge(a.bits + a.bits % 2)
        eid, ok, summ, st = run_factoring(s, N, "gnfs", sieve=a.sieve, linalg=a.linalg)
        out = dict(experiment=eid, verified=ok, summary=summ, times=st.get("times"), matrix=st.get("matrix"),
                   filter=st.get("filter_stats"))
    elif a.cmd == "research":
        from .research import lab
        if a.action == "import-history":
            out = dict(imported=lab.import_research_history(s))
        elif a.action == "smoothness":
            eid, ex, ht = lab.smoothness_check(s)
            out = dict(experiment=eid, exact=ex, ht=ht)
        else:
            from rsalab.keygen import challenge  # path set by research.lab
            N = int(a.n) if a.n else challenge(a.bits + a.bits % 2)
            if a.action == "analyse":
                out = lab.analyse_modulus(N)
            else:
                eid, ok, summ, _ = lab.run_factoring(s, N, a.action)
                out = dict(experiment=eid, verified=ok, summary=summ)
    print(json.dumps(out, indent=1, default=str))
    return 0
