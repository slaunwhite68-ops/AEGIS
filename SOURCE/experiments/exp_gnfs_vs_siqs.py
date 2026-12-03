"""PHASE 4 / E4-A. GNFS versus SIQS on identical CSPRNG balanced semiprimes (N only).

For each size and key: SIQS (aegis.research.siqs), GNFS with the line sieve, and (up to LATTICE_MAX bits)
GNFS with the special-q lattice sieve. Records per-stage times, peak Python heap, relation counts,
filtering efficiency, matrix dimensions/weight and verification. Factors are checked by multiplication and
BPSW + 40-round Miller-Rabin (rsalab.verify). Usage:
  python SOURCE/experiments/exp_gnfs_vs_siqs.py [bits_csv] [keys] [lattice_max_bits] [time_limit_s]
"""
import sys, os, csv, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..")]
from rsalab.keygen import challenge
from rsalab.verify import verify
from aegis.research.siqs import siqs
from aegis.gnfs.driver import run_gnfs

BITS = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "64,72,80,88,96,104").split(",")]
KEYS = int(sys.argv[2]) if len(sys.argv) > 2 else 2
LATTICE_MAX = int(sys.argv[3]) if len(sys.argv) > 3 else 88
TLIM = float(sys.argv[4]) if len(sys.argv) > 4 else 3600
OUT = os.path.join(HERE, "..", "..", "data", "phase4")
os.makedirs(OUT, exist_ok=True)
CSV = os.path.join(OUT, "gnfs_vs_siqs.csv")
rows = []
if os.path.exists(CSV):
    rows = list(csv.DictReader(open(CSV)))


def save():
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(CSV, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})


for bits in BITS:
    for k in range(KEYS):
        prev = [r for r in rows if int(r["bits"]) == bits and int(r["key"]) == k]
        N = int(prev[0]["N"]) if prev else challenge(bits)
        done_m = {r["method"] for r in prev}
        if "SIQS" in done_m:
            r = None
        else:
            r = siqs(N, max_time=TLIM)
        if r is None:
            pass
        else:
          v = verify(N, *r["factor"])["verified"] if r["factor"] else False
          rows.append(dict(bits=bits, key=k, N=str(N), method="SIQS", status=r["status"], verified=v, total_s=r.get("wall_s"),
                         sieve_s=r.get("sieve_s"), linalg_s=r.get("linalg_s"), relations=r.get("relations"),
                         fb_size=r.get("fb_size"), matrix_rows=r.get("matrix_rows"), matrix_cols=r.get("matrix_cols"),
                         candidates=r.get("candidates"), peak_py_kb=r.get("peak_py_kb"),
                         detail=json.dumps(dict(polys=r.get("polys"), fulls=r.get("fulls"), combined=r.get("combined"),
                                                multiplier=r.get("multiplier"), M=r.get("M")))))
          print(bits, k, "SIQS", r["status"], v, round(r.get("wall_s") or 0, 2), flush=True)
          save()
        for sv in ("line", "lattice"):
            if (sv == "lattice" and bits > LATTICE_MAX) or f"GNFS-{sv}" in done_m:
                continue
            g = run_gnfs(N, sieve=sv, max_time=TLIM)
            v = verify(N, *g["factor"])["verified"] if g["factor"] else False
            T, fs, mx, ss = g["times"], g.get("filter_stats") or {}, g.get("matrix") or {}, g.get("sieve_stats") or {}
            rows.append(dict(bits=bits, key=k, N=str(N), method=f"GNFS-{sv}", status=g["status"], verified=v,
                             total_s=T.get("total_s", sum(T.values())), sieve_s=T.get("sieve_s"), linalg_s=T.get("linalg_s"),
                             relations=fs.get("raw"), fb_size=(g.get("fb") or {}).get("rational", 0) + (g.get("fb") or {}).get("algebraic", 0),
                             matrix_rows=mx.get("rows"), matrix_cols=mx.get("cols"), candidates=ss.get("candidates"),
                             peak_py_kb=g.get("peak_py_kb"),
                             detail=json.dumps(dict(times=T, filter=fs, matrix=mx, sieve=ss, poly=dict(f=g["poly"]["f"], m=g["poly"]["m"],
                                                    alpha=g["poly"]["alpha"]), params=g["params"], sqrt=g.get("sqrt"),
                                                    deps_tried=g.get("deps_tried")), default=str)))
            print(bits, k, f"GNFS-{sv}", g["status"], v, {a: round(b, 2) for a, b in T.items()}, mx, fs.get("after_singletons"), flush=True)
            save()
print("done", len(rows))
