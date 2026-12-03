"""PHASE 4 / E4-C. SIQS beyond the GNFS range (112-160 bits) to locate where this pure-Python GNFS would need to
be in order to compete. Output: data/phase4/siqs_extension.csv"""
import sys, os, csv, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..")]
from rsalab.keygen import challenge
from rsalab.verify import verify
from aegis.research.siqs import siqs

BITS = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "112,120,128,136,144,152,160").split(",")]
KEYS = int(sys.argv[2]) if len(sys.argv) > 2 else 1
OUT = os.path.join(HERE, "..", "..", "data", "phase4", "siqs_extension.csv")
rows = list(csv.DictReader(open(OUT))) if os.path.exists(OUT) else []
for bits in BITS:
    for k in range(KEYS):
        if any(int(r["bits"]) == bits and int(r["key"]) == k for r in rows):
            continue
        N = challenge(bits)
        r = siqs(N, max_time=3600)
        v = verify(N, *r["factor"])["verified"] if r["factor"] else False
        rows.append(dict(bits=bits, key=k, N=str(N), status=r["status"], verified=v, total_s=r.get("wall_s"),
                         sieve_s=r.get("sieve_s"), linalg_s=r.get("linalg_s"), relations=r.get("relations"),
                         fb_size=r.get("fb_size"), matrix_rows=r.get("matrix_rows"), matrix_cols=r.get("matrix_cols"),
                         polys=r.get("polys"), peak_py_kb=r.get("peak_py_kb")))
        print(rows[-1], flush=True)
        with open(OUT, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
