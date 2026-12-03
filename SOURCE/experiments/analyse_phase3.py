"""PHASE 3 analysis: aggregates data/phase3/*.csv into LATTICE_EXPERIMENTS.csv (repo root) and
data/phase3/aggregate_*.csv, and fits the residue-size exponent beta = log2|z| / log2 N.
Run after exp_bkz_vs_lll.py, exp_exact_enum_yield.py and exp_relation_census.py:
    python SOURCE/experiments/analyse_phase3.py"""
import os, sys, math
import pandas as pd, numpy as np
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
D = os.path.join(ROOT, "data", "phase3")
bk = pd.read_csv(os.path.join(D, "bkz_vs_lll_summary.csv"))
cand = pd.read_csv(os.path.join(D, "candidates.csv"))
ex = pd.read_csv(os.path.join(D, "exact_enum_yield.csv"))
exv = pd.read_csv(os.path.join(D, "exact_enum_vectors.csv"))
ce = pd.read_csv(os.path.join(D, "relation_census.csv")) if os.path.exists(os.path.join(D, "relation_census.csv")) else None

per = bk[bk["perm"].astype(str) != "ALL"].copy()
fac = bk[bk["perm"].astype(str) == "ALL"].copy()
for c in ["time_s", "red_rhf", "red_log2_orth", "red_gs_slope", "median_log2_dist", "median_log2_z", "min_log2_z",
          "n_z_below_N", "candidates", "relations", "log2_N", "maxrss_growth_kb", "py_peak_kb", "init_rhf", "init_log2_orth"]:
    per[c] = pd.to_numeric(per[c], errors="coerce")
per["beta_median"] = per["median_log2_z"]/per["log2_N"]

# ---- A: reducer comparison, aggregated over keys x permutations (identical inputs per method) ----
agg = (per.groupby(["bits", "n", "method"])
          .agg(cells=("key", "size"), same_lattice_all=("same_lattice", "all"),
               time_s_median=("time_s", "median"), maxrss_kb_max=("maxrss_growth_kb", "max"),
               rhf_init_median=("init_rhf", "median"), rhf_red_median=("red_rhf", "median"),
               log2_orth_red_median=("red_log2_orth", "median"), gs_slope_median=("red_gs_slope", "median"),
               log2_babai_dist_median=("median_log2_dist", "median"),
               beta_median=("beta_median", "median"), candidates=("candidates", "sum"),
               z_below_N=("n_z_below_N", "sum"), relations=("relations", "sum")).reset_index())
fac2 = fac.groupby(["bits", "n", "method"]).agg(keys=("key", "size"), factored=("factored", lambda s: int((s.astype(str) == "True").sum()))).reset_index()
agg = agg.merge(fac2, on=["bits", "n", "method"], how="left")
agg.to_csv(os.path.join(D, "aggregate_bkz_vs_lll_by_bits.csv"), index=False)
byn = (per[per["same_lattice"].astype(str) == "True"].groupby(["n", "method"])
          .agg(cells=("key", "size"), rhf=("red_rhf", "median"), log2_orth=("red_log2_orth", "median"),
               babai_log2_dist=("median_log2_dist", "median"), beta_median=("beta_median", "median"),
               candidates=("candidates", "sum"), z_below_N=("n_z_below_N", "sum"), relations=("relations", "sum"),
               time_median=("time_s", "median"), time_max=("time_s", "max")).reset_index())
byn.to_csv(os.path.join(D, "aggregate_bkz_vs_lll.csv"), index=False)

# paired comparison: does BKZ change beta relative to fplll LLL on the SAME (key, perm)?
pairs = []
for (bits, n), g in per.groupby(["bits", "n"]):
    base = g[g["method"] == "fplll_lll"].set_index(["key", "perm"])["beta_median"]
    for m in sorted(g["method"].unique()):
        if m == "fplll_lll": continue
        o = g[g["method"] == m].set_index(["key", "perm"])["beta_median"]
        j = pd.concat([base, o], axis=1, keys=["lll", "m"]).dropna()
        if len(j) >= 3:
            d = j["m"] - j["lll"]
            w = stats.wilcoxon(d) if (d != 0).any() else None
            pairs.append(dict(bits=bits, n=n, method=m, pairs=len(j), mean_delta_beta=d.mean(),
                              wilcoxon_p=(w.pvalue if w is not None else 1.0)))
pd.DataFrame(pairs).to_csv(os.path.join(D, "paired_beta_vs_fplll_lll_by_bits.csv"), index=False)
# pooled over bit sizes, per n (quoted in BKZ_VS_LLL.md)
pooled = []
for n, g in per[per["same_lattice"].astype(str) == "True"].groupby("n"):
    base = g[g["method"] == "fplll_lll"].set_index(["key", "perm"])["beta_median"]
    for m in sorted(g["method"].unique()):
        if m == "fplll_lll": continue
        o = g[g["method"] == m].set_index(["key", "perm"])["beta_median"]
        j = pd.concat([base, o], axis=1, keys=["lll", "m"]).dropna(); d = j["m"] - j["lll"]
        w = stats.wilcoxon(d) if (d != 0).any() else None
        pooled.append(dict(n=n, method=m, pairs=len(j), mean_delta_beta=d.mean(), median_delta_beta=d.median(),
                           wilcoxon_p=(w.pvalue if w is not None else 1.0)))
pd.DataFrame(pooled).to_csv(os.path.join(D, "paired_beta_vs_fplll_lll.csv"), index=False)
print(pd.DataFrame(pooled).round(4).to_string())

# ---- C: exact enumeration, aggregated ----
exa = (ex.groupby(["bits", "n", "c"])
         .agg(keys=("key", "size"), K=("K", "first"), top1_ok=("top1_equals_exact_cvp", "all"),
              beta_median=("median_log2_z_over_log2N", "median"),
              beta_min=("min_log2_z", lambda s: np.nan), z_below_N=("n_z_below_N", "sum"),
              observed=("observed_relations", "sum"), expected_HT=("expected_relations_HT", "sum"),
              expected_matched=("expected_relations_matched_random", "sum"), needed=("needed", "first"),
              factored=("factored", "sum")).reset_index())
ex["log2N"] = ex["bits"]  # nominal
mins = ex.assign(bmin=ex["min_log2_z"]/ex["bits"]).groupby(["bits", "n", "c"])["bmin"].min().reset_index()
exa = exa.drop(columns="beta_min").merge(mins.rename(columns={"bmin": "beta_min"}), on=["bits", "n", "c"])
exa.to_csv(os.path.join(D, "aggregate_exact_enum.csv"), index=False)
tot_obs = ex["observed_relations"].sum(); tot_E = ex["expected_relations_HT"].sum(); tot_M = ex["expected_relations_matched_random"].sum()
# Poisson test of observed vs HT expectation (two-sided, exact)
p_lo = stats.poisson.cdf(tot_obs, tot_E); p_hi = stats.poisson.sf(tot_obs-1, tot_E)
print(f"exact top-K: observed={tot_obs} expected_HT={tot_E:.2f} expected_matched_random={tot_M:.2f} "
      f"ratio={tot_obs/tot_E:.3f} poisson two-sided p={min(1, 2*min(p_lo, p_hi)):.3g}")

# beta trend: fit beta_median ~ a + b*bits for c=1 (exact enumeration)
e1 = ex[ex["c"] == 1.0]
for n in sorted(e1["n"].unique()):
    g = e1[e1["n"] == n]
    lr = stats.linregress(g["bits"], g["median_log2_z_over_log2N"])
    print(f"exact enum n={n}: beta_median = {lr.intercept:.3f} + {lr.slope:.4f}*bits (r={lr.rvalue:.2f}, p={lr.pvalue:.2g})")

# ---- combined LATTICE_EXPERIMENTS.csv ----
A = per.assign(experiment="E3-A_reducer_comparison", c=1.0)[["experiment", "bits", "n", "c", "key", "perm", "method", "same_lattice", "time_s",
        "maxrss_growth_kb", "log2_det", "init_log2_b1", "init_rhf", "init_log2_orth", "red_log2_b1", "red_rhf", "red_log2_orth",
        "red_gs_slope", "median_log2_dist", "candidates", "min_log2_z", "median_log2_z", "n_z_below_N", "relations", "log2_N"]]
A = A.merge(fac[["key", "method", "needed", "factored"]], on=["key", "method"], how="left")
C = ex.assign(experiment="E3-C_exact_topK", method="exact_enumeration_topK", perm=0,
              time_s=ex["enum_time_s"], candidates=ex["valid_candidates"], median_log2_dist="",
              relations=ex["observed_relations"], log2_N=ex["bits"])[["experiment", "bits", "n", "c", "key", "perm", "method", "time_s",
              "candidates", "min_log2_z", "median_log2_z", "n_z_below_N", "relations", "expected_relations_HT",
              "expected_relations_matched_random", "needed", "factored", "log2_N", "log2_dist_top1", "log2_dist_topK"]]
parts = [A, C]
if ce is not None:
    B = ce.assign(experiment="E3-B_census", method="exhaustive_census", key=ce["rep"])
    parts.append(B)
L = pd.concat(parts, ignore_index=True, sort=False)
L.to_csv(os.path.join(ROOT, "LATTICE_EXPERIMENTS.csv"), index=False)
print("LATTICE_EXPERIMENTS.csv rows", len(L))
print(agg.to_string(max_rows=200))
print(exa.to_string())
print(pd.DataFrame(pairs).to_string())
if ce is not None: print(ce.to_string())

# ---- B: census summary ----
if ce is not None:
    cs = ce.copy(); cs["ratio_census_over_HT"] = cs["relations_exist"]/cs["expected_independent_HT"]
    det = pd.read_csv(os.path.join(D, "census_relations_detail.csv"))
    print("census: cells", len(cs), "cells with >= n+2 relations:", int(cs["enough"].sum()),
          "| total relations", int(cs["relations_exist"].sum()), "vs HT-independent", round(cs["expected_independent_HT"].sum(), 1))
    print("true relations: dist/CVP-dist median", round(det["dist_over_cvp"].median(), 1), "min", round(det["dist_over_cvp"].min(), 2),
          "| log10 GH rank median", round(det["log10_rank_GH"].median(), 1), "min", round(det["log10_rank_GH"].min(), 1))
    cs.to_csv(os.path.join(D, "aggregate_census.csv"), index=False)

# ---- D: large factor base (sr-pairs) ----
fb = [pd.read_csv(os.path.join(D, f)) for f in ("large_fb_yield.csv", "large_fb_yield_n48_88_100.csv") if os.path.exists(os.path.join(D, f))]
if fb:
    fb = pd.concat(fb, ignore_index=True)
    fba = fb.groupby(["bits", "n"]).agg(keys=("key", "size"), K=("K", "sum"), beta_median=("beta_median", "median"),
              obs=("obs_B_smooth", "sum"), null=("expected_B_size_only", "sum")).reset_index()
    fba["obs_over_null"] = fba["obs"]/fba["null"]
    need = fb.groupby(["bits", "n"])["pi_B"].first().values + 1
    fba["log10_cands_needed_obs"] = np.where(fba["obs"] > 0, np.log10(need*fba["K"]/fba["obs"].clip(lower=1e-9)), np.nan)
    fba["log10_cands_needed_null"] = np.where(fba["null"] > 0, np.log10(need*fba["K"]/fba["null"].where(fba["null"] > 0, 1.0)), np.nan)
    fba.to_csv(os.path.join(D, "aggregate_large_fb.csv"), index=False)
    print(fba.round(3).to_string())
    o, e = fba["obs"].sum(), fba["null"].sum()
    print(f"sr-pair yield: observed {o} vs size-only null {e:.1f}; ratio {o/e:.3f}; poisson two-sided p="
          f"{min(1, 2*min(stats.poisson.cdf(o, e), stats.poisson.sf(o-1, e))):.3g}")
    g = fba.dropna(subset=["log10_cands_needed_null"])
    lin = np.polyfit(g["bits"], g["log10_cands_needed_null"], 1); pw = np.polyfit(np.log10(g["bits"]), g["log10_cands_needed_null"], 1)
    rl = g["log10_cands_needed_null"] - np.polyval(lin, g["bits"]); rp = g["log10_cands_needed_null"] - np.polyval(pw, np.log10(g["bits"]))
    k = len(g); aic = lambda r: k*np.log(np.sum(r**2)/k) + 4
    print(f"candidates needed (null), exponential fit: log10 C = {lin[1]:.2f} + {lin[0]:.4f} * bits  (AIC {aic(rl):.2f}); "
          f"power fit: C ~ bits^{pw[0]:.2f}  (AIC {aic(rp):.2f}); range {g.bits.min()}-{g.bits.max()} bits")

# ---- F: support exclusion ----
fp = os.path.join(D, "support_exclusion.csv")
if os.path.exists(fp):
    se = pd.read_csv(fp)
    print("support-exclusion lemma holds on all candidates:", bool(se["lemma_holds_all"].all()), "cells", len(se), "vectors", int(se["K"].sum()))
    sea = se.groupby(["bits", "n"]).agg(free_primes=("median_free_primes", "median"), obs=("observed", "sum"),
              E_full=("expected_full_HT", "sum"), E_match=("expected_match", "sum"), E_coprime=("expected_match_coprime", "sum")).reset_index()
    sea.to_csv(os.path.join(D, "aggregate_support_exclusion.csv"), index=False)
    print(sea.round(2).to_string())
    O, Ef, Ec = se["observed"].sum(), se["expected_full_HT"].sum(), se["expected_match_coprime"].sum()
    print(f"support exclusion totals: observed {O}, size-only HT {Ef:.1f} (ratio {O/Ef:.2f}), coprime-conditioned {Ec:.1f} (ratio {O/Ec:.2f})")

# ---- E: oracle bound ----
op = os.path.join(D, "oracle_bounds.csv")
if os.path.exists(op):
    ob = pd.read_csv(op)
    print(ob[ob["bits"].isin([512, 1024, 2048])][["bits", "variant", "n", "pi_B", "alpha_at_N", "S_converged", "log2_Zstar",
          "Zstar_over_N_exponent", "log2_W", "log2_W_per_relation"]].round(2).to_string())
