"""PHASE 4 / E4-B. Linear algebra inside GNFS: dense bit-packed Gaussian elimination vs scalar Wiedemann, on the
same moduli as E4-A (key 0 at each size). Each run is a full GNFS (line sieve) so the matrix is the real one.
Output: data/phase4/gnfs_linalg.csv"""
import sys, os, csv, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..")]
from rsalab.verify import verify
from aegis.gnfs.driver import run_gnfs

BITS = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "64,72").split(",")]
OUT = os.path.join(HERE, "..", "..", "data", "phase4")
src = list(csv.DictReader(open(os.path.join(OUT, "gnfs_vs_siqs.csv"))))
rows = []
for bits in BITS:
    N = int(next(r["N"] for r in src if int(r["bits"]) == bits and r["key"] == "0"))
    for la in ("gauss", "wiedemann"):
        g = run_gnfs(N, sieve="line", linalg=la, max_time=3600)
        ok = verify(N, *g["factor"])["verified"] if g["factor"] else False
        m = g.get("matrix") or {}
        rows.append(dict(bits=bits, N=str(N), linalg=la, status=g["status"], verified=ok, linalg_s=g["times"].get("linalg_s"),
                         total_s=g["times"].get("total_s"), matrix_rows=m.get("rows"), matrix_cols=m.get("cols"),
                         weight=m.get("weight"), dependencies=m.get("dependencies"),
                         detail=json.dumps(g.get("linalg_stats") or m, default=str)))
        print(rows[-1], flush=True)
        with open(os.path.join(OUT, "gnfs_linalg.csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
