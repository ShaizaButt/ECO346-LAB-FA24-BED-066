"""ECO346 Assignment 3 (Section B) - remittances maps. Python. Reg no FA24-BED-066 -> k = 66.
Every file is read straight from the course repository URL (no local copies).
Run:  python code/remittances_a3.py   (writes figures/*.svg and results.json)"""
import json, io, urllib.request
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

plt.rcParams["svg.fonttype"] = "none"
BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
RAW  = BASE + "external/wb_remittances_raw/"
F_REM  = RAW + "API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"
F_META = RAW + "Metadata_Country_API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"
F_MAP  = BASE + "geo/world_ne110.gpkg"
F_CTRY = BASE + "countries.csv"
F_WDI  = BASE + "wdi_multi.csv"
R = {}                                   # every reported number goes in here
SRC = "World Bank WDI, BX.TRF.PWKR.DT.GD.ZS"

# ---------- focus country ----------
N = 66
k = ((N - 1) % 217) + 1
ctry = pd.read_csv(F_CTRY)
focus = ctry.iloc[k - 1]
R["k"] = k; R["focus_iso3"] = focus.iso3; R["focus_name"] = focus.country

# ---------- Q1.1 raw file -> long, drop aggregates ----------
raw  = pd.read_csv(F_REM, skiprows=4, encoding="utf-8-sig")        # 4 lines of notes above header
meta = pd.read_csv(F_META, encoding="utf-8-sig")
raw = raw.loc[:, ~raw.columns.str.startswith("Unnamed")]
meta = meta.loc[:, ~meta.columns.str.startswith("Unnamed")]
yrs = [c for c in raw.columns if c.isdigit()]
long = raw.melt(id_vars=["Country Name", "Country Code"], value_vars=yrs,
                var_name="year", value_name="remit").assign(year=lambda d: d.year.astype(int))
j = long.merge(meta[["Country Code", "Region"]], on="Country Code", how="left", indicator=True)
R["raw_rows_codes"] = int(raw["Country Code"].nunique())
R["meta_rows"] = len(meta)
R["codes_not_in_meta"] = sorted(j.loc[j._merge == "left_only", "Country Code"].unique().tolist())
econ = j[j.Region.notna()].drop(columns="_merge")                  # aggregates have no Region
R["economies"] = int(econ["Country Code"].nunique())
R["economies_with_2023"] = int(econ[(econ.year == 2023) & econ.remit.notna()]["Country Code"].nunique())
v23 = econ[econ.year == 2023].set_index("Country Code").remit.dropna()
v13 = econ[econ.year == 2013].set_index("Country Code").remit.dropna()

# ---------- Q1.2 three-key join ----------
with urllib.request.urlopen(F_MAP) as r: buf = r.read()
world = gpd.read_file(io.BytesIO(buf))
R["map_units"] = len(world)
def hits(key, vals): return int(world[key].isin(vals.index).sum())
for key in ["ISO_A3", "ISO_A3_EH", "ADM0_A3"]:
    R["join_" + key] = hits(key, v23)

# ---------- Q1.3 anti-joins with best key ----------
best = max(["ISO_A3", "ISO_A3_EH", "ADM0_A3"], key=lambda c: R["join_" + c]); R["best_key"] = best
econ_codes = set(econ["Country Code"])
R["antijoin_map_no_value"] = world.loc[~world[best].isin(v23.index), ["ADMIN", best]].values.tolist()
R["antijoin_econ_no_map_unit"] = sorted(c for c in econ_codes if c not in set(world[best]))
R["antijoin_econ_no_map_unit_WITH_2023_value"] = sorted(c for c in v23.index if c not in set(world[best]))
R["ISO_A3_minus99"] = world.loc[world.ISO_A3 == "-99", "ADMIN"].tolist()
world["key"] = world[best]
world.loc[world.ADMIN == "Kosovo", "key"] = "XKX"   # Natural Earth has -99 here (ADM0_A3 = KOS); World Bank code is XKX
R["recoded"] = ["Kosovo", "-99 -> XKX"]
R["final_with_value"] = int(world.key.isin(v23.index).sum())
world["v23"] = world.key.map(v23)
world["v13"] = world.key.map(v13)
world["chg"] = world.v23 - world.v13

# ---------- Q1.4 focus country ----------
f = focus.iso3
R["focus_2023"] = None if f not in v23.index else float(v23[f])
R["focus_in_map"] = bool(f in set(world.key))
R["focus_in_econ"] = f in econ_codes

# ---------- helpers ----------
EE, WM = "EPSG:8857", "EPSG:3857"
w = world[world.CONTINENT != "Antarctica"].copy()
GRAY = "#d0d0d0"

def draw(ax, gdf, col, bins, cmap, norm_title, crs, legend_title):
    cm = plt.get_cmap(cmap, len(bins) - 1)
    cols = [cm(i) for i in range(len(bins) - 1)]
    norm = BoundaryNorm(bins, len(cols))
    p = gdf.to_crs(crs)
    p[p[col].isna()].plot(ax=ax, color=GRAY, edgecolor="white", linewidth=.25)
    q = p[p[col].notna()]
    q.plot(ax=ax, column=col, cmap=ListedColormap(cols), norm=norm, edgecolor="white", linewidth=.25)
    ax.set_axis_off()
    lab = []
    for i in range(len(bins) - 1):
        lo, hi = bins[i], bins[i + 1]
        lab.append(f"< {hi:g}" if np.isinf(lo) else (f"≥ {lo:g}" if np.isinf(hi) else f"{lo:g} to < {hi:g}"))
    h = [Patch(fc=c, ec="none", label=l) for c, l in zip(cols, lab)] + [Patch(fc=GRAY, ec="none", label="No data")]
    ax.legend(handles=h, title=legend_title, loc="lower left", frameon=False, fontsize=8, title_fontsize=8.5)
    return p

BINS = [0, 1, 2, 5, 10, 20, np.inf]
def map_q1(path):
    fig, ax = plt.subplots(figsize=(11, 5.6))
    draw(ax, w, "v23", BINS, "YlGnBu", "", EE, "% of GDP")
    ax.set_title("Personal remittances received (% of GDP), 2023\nSource: " + SRC + " | Projection: Equal Earth (EPSG:8857) | Antarctica omitted", fontsize=10)
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)

# ---------- Q2 projections ----------
# ---------- Lab W2: Robinson beside Equal Earth ----------
ROB = "ESRI:54030"
def shares(crs):
    a = w.to_crs(crs).area
    s = a.groupby(w.CONTINENT).sum()
    return s / s.sum() * 100
tab = pd.DataFrame({"Equal Earth": shares(EE), "Robinson": shares(ROB), "Web Mercator": shares(WM)})
print(tab.round(2))
code = f if f in set(w.key) else "PAK"
a = {c: w[w.key == code].to_crs(c).area.sum() for c in (ROB, EE)}
print("area ratio Robinson/Equal Earth", code, a[ROB] / a[EE])
fig, axs = plt.subplots(1, 2, figsize=(20, 6.2))
for ax, crs, nm in zip(axs, [ROB, EE], ["Robinson (ESRI:54030)", "Equal Earth (EPSG:8857)"]):
    draw(ax, w, "v23", BINS, "YlGnBu", "", crs, "% of GDP"); ax.set_title(nm, fontsize=10)
fig.suptitle("Personal remittances received (% of GDP), 2023 | Source: " + SRC + " | Antarctica omitted", fontsize=10.5, y=1.0)
fig.savefig("figures/w2_robinson_vs_equal_earth.svg", bbox_inches="tight")
