"""ECO346 Assignment 4 (Section B) - foreign remittances across Pakistan's districts, PSLM 2019-20.
Python. Reg no FA24-BED-066 -> k = ((66-1) mod 126)+1 = 66. All files read from the course repository URLs.
Run: python code/remittances_a4.py  (writes figures/*.svg and results.json)"""
import io, json, urllib.request
import numpy as np, pandas as pd, geopandas as gpd, mapclassify as mc
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
plt.rcParams["svg.fonttype"] = "none"
B = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
R = {}
SRC = "PSLM 2019-20 household file"
CRS = "+proj=aea +lat_1=25 +lat_2=35 +lat_0=30 +lon_0=69 +datum=WGS84 +units=m"   # Albers equal-area, centred on Pakistan
PROJ = "Albers equal-area (lat1 25, lat2 35, lon0 69)"

# ---------- data ----------
h = pd.read_csv(B + "pslm_hh_subset.csv")
codes = pd.read_csv(B + "geo/pslm2019_district_codes.csv")
with urllib.request.urlopen(B + "geo/pak_districts_pslm2019.gpkg") as r: m = gpd.read_file(io.BytesIO(r.read()))
N = 66; k = ((N - 1) % 126) + 1
fd = codes.iloc[k - 1]; R.update(k=k, focus_code=int(fd.dist_code), focus_name=fd.pslm_name)

# ---------- Q1 district shares ----------
R["hh_total"] = len(h); R["hh_missing_remit"] = int(h.hh_inc_remit_for.isna().sum())
d = h.dropna(subset=["hh_inc_remit_for"]).copy()
d["y"] = (d.hh_inc_remit_for > 0).astype(float); d["wy"] = d.hhweight * d.y
g = d.groupby("dist_code").agg(n=("y", "size"), sw=("hhweight", "sum"), swy=("wy", "sum"),
                               sw2=("hhweight", lambda x: (x ** 2).sum()))
g["share"] = g.swy / g.sw * 100
g["n_file"] = h.groupby("dist_code").size()
g["n_eff"] = g.sw ** 2 / g.sw2                                     # Kish effective sample size
R["districts"] = len(g)
m = m.merge(g[["n", "n_file", "share", "n_eff"]], left_on="dist_code", right_index=True, how="left")
R["map_units"] = len(m); R["map_units_with_value"] = int(m.share.notna().sum())
R["n_lt50"] = int((g.n < 50).sum()); R["n_lt50_using_all_rows"] = int((g.n_file < 50).sum())
R["n_zero"] = int((g.share == 0).sum())
R["lt50_districts"] = g[g.n < 50].join(codes.set_index("dist_code").pslm_name)[["pslm_name", "n"]].values.tolist()
R["unsurveyed"] = m[m.in_pslm == 0].district.tolist()
s = g.share.values

# ---------- Q2.1 quantile breaks ----------
q = mc.Quantiles(s, k=5)
R["quantile_bins"] = [round(x, 3) for x in q.bins]
R["quantile_class_counts"] = np.bincount(q.yb, minlength=5).tolist()
R["quantile_raw_cuts"] = [round(float(x), 3) for x in np.quantile(s, [.2, .4, .6, .8])]
# ---------- Q2.2 own classification: zero as its own class, quartiles of the positive shares ----------
pos = s[s > 0]
cuts = np.round(np.quantile(pos, [.25, .5, .75]), 0)
own_bins = [0.0] + cuts.tolist() + [float(np.ceil(s.max()))]            # upper edges of classes 2..5 ; class 1 is exactly 0
R["own_cuts_rounded"] = cuts.tolist()
def own_class(v): return 1 if v == 0 else 2 + int(np.searchsorted(cuts, v, side="left"))   # classes 1..5; class 1 = exactly zero
fj = mc.FisherJenks(s, k=5)
R["fj_bins"] = [round(x, 2) for x in fj.bins]
R["fj_lower_edge"] = round(float(s.min()), 2)
g["own_cls"] = [own_class(v) for v in s]; g["fj_cls"] = fj.yb + 1
R["own_class_counts"] = np.bincount(g.own_cls - 1, minlength=5).tolist()
R["fj_class_counts"] = np.bincount(g.fj_cls - 1, minlength=5).tolist()
m = m.merge(g[["own_cls", "fj_cls"]], left_on="dist_code", right_index=True, how="left")

GRAY = "#cfcfcf"; PAL = ["#fff5eb", "#fdd0a2", "#fd8d3c", "#d94801", "#7f2704"]
def lab_own():
    c = cuts
    return ["0 (none in sample)", f"> 0 to {c[0]:g}", f"> {c[0]:g} to {c[1]:g}", f"> {c[1]:g} to {c[2]:g}", f"> {c[2]:g}"]
def lab_fj():
    b = fj.bins; lo = s.min()
    return [f"{lo:.1f} to {b[0]:.1f}", f"> {b[0]:.1f} to {b[1]:.1f}", f"> {b[1]:.1f} to {b[2]:.1f}", f"> {b[2]:.1f} to {b[3]:.1f}", f"> {b[3]:.1f} to {b[4]:.1f}"]

def cmap_draw(ax, p, col, labs, title, legtitle="Households receiving foreign\nremittances (weighted %)"):
    ns = p[p.in_pslm == 0]; sv = p[p.in_pslm == 1]
    ns.plot(ax=ax, color=GRAY, edgecolor="white", linewidth=.3)
    p.loc[p[col].isna() & (p.in_pslm != 0)].plot(ax=ax, color=GRAY, edgecolor="white", linewidth=.3)
    for i in range(5):
        sub = sv[sv[col] == i + 1]
        if len(sub): sub.plot(ax=ax, color=PAL[i], edgecolor="white", linewidth=.3)
    small = sv[sv.n < 50]
    small.plot(ax=ax, facecolor="none", edgecolor="black", hatch="/////", linewidth=0)
    for _, r_ in p[p.in_pslm == 0].iterrows():
        c = r_.geometry.representative_point(); ax.text(c.x, c.y, "not surveyed", fontsize=5, ha="center", va="center", style="italic")
    ax.set_axis_off(); ax.set_title(title, fontsize=9.5)
    hnd = [Patch(fc=PAL[i], ec="none", label=labs[i]) for i in range(5)] + [
        Patch(fc=GRAY, ec="none", label="Not surveyed"), Patch(fc="white", ec="black", hatch="/////", label="Fewer than 50 households")]
    ax.legend(handles=hnd, title=legtitle, loc="upper center", frameon=False, fontsize=8, title_fontsize=8.5, bbox_to_anchor=(0.5, 0.02), ncol=3)


# ---------- Q3 provinces ----------
# ---------- Lab D3: unweighted shares ----------
g["unw"] = d.groupby("dist_code").y.mean() * 100
fu = mc.FisherJenks(g.unw.values, k=5); g["unw_cls"] = fu.yb + 1
m = m.merge(g[["unw", "unw_cls"]], left_on="dist_code", right_index=True, how="left")
def lab(b, lo):
    return [f"{lo:.1f} to {b[0]:.1f}"] + [f"> {b[i-1]:.1f} to {b[i]:.1f}" for i in range(1, 5)]
mp = m.to_crs(CRS)
fig, axs = plt.subplots(1, 2, figsize=(17, 8.2))
cmap_draw(axs[0], mp, "fj_cls", lab_fj(), "A. Weighted (Assignment 4)", "Households receiving foreign\nremittances (weighted %)")
cmap_draw(axs[1], mp, "unw_cls", lab(fu.bins, g.unw.min()), "B. Unweighted", "Households receiving foreign\nremittances (unweighted %)")
fig.suptitle(f"Foreign remittances by district, PSLM 2019-20, Fisher-Jenks 5 classes | Projection: {PROJ}", fontsize=10.5, y=.98)
fig.savefig("figures/d3_weighted_vs_unweighted.svg", bbox_inches="tight")
r = g.loc[int(fd.dist_code)]
print("focus weighted", r.share, r.fj_cls, "unweighted", r.unw, r.unw_cls)
print("breaks", fu.bins, "zeros", int((g.unw == 0).sum()), "changed class", int((g.fj_cls != g.unw_cls).sum()), "mean abs diff", (g.unw - g.share).abs().mean())
