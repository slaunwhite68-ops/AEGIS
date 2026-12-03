"""Draws figures/phase3_summary.png from data/phase3/*.csv (run analyse_phase3.py first).
Same drawing code as the recorded notebook cell; the plugin style helpers are replaced by plain rcParams."""
import os
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter, NullLocator
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
D = os.path.join(ROOT, "data", "phase3")
plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
def panel_letter(ax, s): ax.text(-0.16, 1.02, s, transform=ax.transAxes, fontweight="bold", fontsize=9, va="bottom")
def logticks(ax, ticks):
    ax.yaxis.set_major_locator(FixedLocator(ticks)); ax.yaxis.set_major_formatter(FixedFormatter([f"{t:g}" for t in ticks]))
    ax.yaxis.set_minor_locator(NullLocator())
ex = pd.read_csv(f"{D}/exact_enum_yield.csv"); bk = pd.read_csv(f"{D}/bkz_vs_lll_summary.csv")
fb = pd.read_csv(f"{D}/aggregate_large_fb.csv"); se = pd.read_csv(f"{D}/support_exclusion.csv")
ob = pd.read_csv(f"{D}/oracle_bounds.csv"); ac = pd.read_csv(f"{D}/approx_cvp_floor.csv")
fig, axs = plt.subplots(2, 2, figsize=(7.2, 6.2), constrained_layout=True)
cols = {24: "#9db4d6", 32: "#4f7fbf", 48: "#1f3f73"}
ax = axs[0, 0]; e1 = ex[ex.c == 1.0]
for n in (24, 32, 48):
    g = e1[e1.n == n]; med = g.groupby("bits").median_log2_z_over_log2N.median()
    ax.scatter(g.bits, g.median_log2_z_over_log2N, s=8, color=cols[n], alpha=0.5, lw=0)
    ax.plot(med.index, med.values, color=cols[n], lw=1.2, label=f"exact top-5000, n = {n}")
per = bk[bk.perm.astype(str) != "ALL"].copy()
for c in ("median_log2_z", "log2_N"): per[c] = pd.to_numeric(per[c], errors="coerce")
per["beta"] = per.median_log2_z/per.log2_N
for m, ls, lab in (("fplll_lll", ":", "Babai after LLL, n = 48"), ("fplll_bkz_40", "--", "Babai after BKZ-40, n = 48")):
    g = per[(per.n == 48) & (per.method == m)].groupby("bits").beta.median()
    ax.plot(g.index, g.values, color="#c0504d", ls=ls, lw=1.1, label=lab)
ax.axhline(1, color="0.4", lw=0.7); ax.axhline(0.5, color="0.4", lw=0.7, ls="--")
ax.text(128, 1.04, "|z| = N", ha="right", va="bottom", color="0.35", fontsize=7)
ax.text(128, 0.52, "|z| = √N (QS-size residue)", ha="right", va="bottom", color="0.35", fontsize=7)
ax.set_yscale("log"); logticks(ax, [0.5, 1, 2, 4, 8]); ax.set_ylim(0.42, 9)
ax.set_xlabel("modulus size (bits)"); ax.set_ylabel("β = log₂|z| / log₂N"); ax.legend(fontsize=6.5, loc="upper left"); panel_letter(ax, "a")
ax = axs[0, 1]
ex_tot = (ex.observed_relations.sum(), ex.expected_relations_HT.sum(), ex.expected_relations_matched_random.sum(), np.nan)
se_tot = (se.observed.sum(), se.expected_full_HT.sum(), se.expected_match.sum(), se.expected_match_coprime.sum())
fbr = pd.concat([pd.read_csv(f"{D}/large_fb_yield.csv"), pd.read_csv(f"{D}/large_fb_yield_n48_88_100.csv")])
fb_tot = (fbr.obs_B_smooth.sum(), np.nan, fbr.expected_B_size_only.sum(), np.nan)
groups = ["E3-C exact top-K\nz pₙ-smooth", "E3-F repeat\nz pₙ-smooth", "E3-D sr-pairs\nz B-smooth"]
vals = [ex_tot, se_tot, fb_tot]; labs = ["observed", "HT, size only", "matched random", "matched random,\ncoprime to supp(e)"]
bc = ["#1f3f73", "#bdbdbd", "#8c8c8c", "#e08a3c"]; w = 0.2; x = np.arange(3)
for k in range(4): ax.bar(x+(k-1.5)*w, [vv[k] for vv in vals], width=w, color=bc[k], label=labs[k])
ax.set_xticks(x); ax.set_xticklabels(groups, fontsize=7); ax.set_ylabel("relations found or expected")
ax.legend(fontsize=6.5, loc="upper left"); panel_letter(ax, "b")
ax = axs[1, 0]
g = fb.dropna(subset=["log10_cands_needed_null"])
ax.scatter(g.bits, g.log10_cands_needed_null, color="#8c8c8c", s=18, label="size-only null rate", zorder=3)
go = fb.dropna(subset=["log10_cands_needed_obs"])
ax.scatter(go.bits, go.log10_cands_needed_obs, color="#1f3f73", s=18, marker="D", label="observed rate", zorder=3)
lin = np.polyfit(g.bits, g.log10_cands_needed_null, 1); xs = np.linspace(40, 100, 50)
ax.plot(xs, np.polyval(lin, xs), color="0.3", lw=0.9, label=f"log₁₀ C = {lin[1]:.2f} + {lin[0]:.3f}·bits")
ax.set_xlabel("modulus size (bits)"); ax.set_ylabel("log₁₀ candidates for π(B)+1 sr-pairs"); ax.legend(fontsize=6.5, loc="upper left"); panel_letter(ax, "c")
ax = axs[1, 1]
o = ob[(ob.bits == 2048) & (ob.variant == "fac_relation_piB=n") & (ob.n >= 1000)].sort_values("n")
ax.plot(o.n, o.log2_W, color="#1f3f73", marker="o", ms=3, lw=1.2, label="oracle bound (perfect |z| order)")
for b, ls in ((300, "--"), (500, ":")):
    a = ac[ac.bkz_block == b].sort_values("n")
    ax.plot(a.n, a.log10_total_candidates*np.log2(10), color="#c0504d", ls=ls, marker="s", ms=2.5, lw=1.2, label=f"BKZ-{b} + Babai floor")
ax.axhline(112, color="0.4", lw=0.7); ax.text(1.05e3, 96, "112-bit level of RSA-2048", fontsize=7, color="0.35", va="top")
ax.set_xscale("log"); ax.set_yscale("log"); logticks(ax, [16, 64, 256, 1024, 4096]); ax.set_ylim(12, 6000)
ax.set_xlabel("lattice primes n (lattice dimension)"); ax.set_ylabel("log₂ lattice vectors to inspect")
ax.legend(fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, frameon=False); panel_letter(ax, "d")
fig.savefig(os.path.join(ROOT, "figures", "phase3_summary.png"), dpi=300); plt.close(fig)
print("written figures/phase3_summary.png")
