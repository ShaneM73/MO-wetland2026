"""Images for the 'Twenty watersheds' step of the overview: leave-one-watershed-out results (48_lowo.py, 48b_lowo_intensity.py).
Writes <out>/data/img/mw_map.webp (watersheds coloured by held-out AP), mw_lowo.webp (AP by input set) and, when the
intensity test has run, mw_int.webp. Fen locations are not drawn: the watersheds are shown only as HUC12 outlines."""
import sys
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
P = Path("/home/sgf.edubear.net/xm7303/Wetland2026"); D = P / "data"; PILOT = "110100070301"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "..") / "data/img"
INK, MUTED, RULE, ACC, WARM = "#1c2622", "#5d6b64", "#d5ddd7", "#1f6f5c", "#c45a1c"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": RULE, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False})
r = pd.read_csv(P / "reports/lowo/lowo_results.csv", dtype={"huc12": str})
ap = lambda e, s: r[(r.exp == e) & (r.set == s)].set_index("huc12").ap


def save(fig, name):
    fig.savefig(OUT / "_tmp.png", dpi=170, facecolor="white"); plt.close(fig)
    from PIL import Image
    Image.open(OUT / "_tmp.png").convert("RGB").save(OUT / name, quality=88, method=6); (OUT / "_tmp.png").unlink()
    print(name, (OUT / name).stat().st_size // 1000, "kB")


# ---- map: watersheds coloured by the held-out AP of the map model (terrain + HAND + soils where NISAR is missing)
a_map, a_ter = ap("B_all", "all_gw_s2"), ap("A_terrain", "topo_gw")
rows = []
for h in a_ter.index:
    g = gpd.read_file((D if h == PILOT else D / "watersheds" / h) / "boundaries/pilot_huc12.gpkg", layer="huc").to_crs(26915)
    rows.append(dict(huc12=h, ap=a_map.get(h, a_ter[h]), full=h in a_map.index, geometry=g.union_all()))
w = gpd.GeoDataFrame(rows, crs=26915)
mo = gpd.read_file(f"zip://{D/'boundaries/tl_2024_us_state.zip'}"); mo = mo[mo.STUSPS == "MO"].to_crs(26915)
fig, ax = plt.subplots(figsize=(7.2, 5.6), layout="constrained")
mo.plot(ax=ax, color="#f3f5f2", edgecolor=MUTED, lw=0.8)
norm = Normalize(0, 0.9)
w.plot(ax=ax, column="ap", cmap="YlGnBu", norm=norm, edgecolor=INK, lw=0.5)
w[~w.full].plot(ax=ax, facecolor="none", edgecolor=INK, lw=0.5, hatch="////")
for h, lab, off in ((PILOT, "Strother Creek (pilot)", (10, 62)), ("103001021306", "Rivaux Creek", (-10, 30))):
    c = w[w.huc12 == h].geometry.iloc[0].representative_point()
    ax.annotate(lab, (c.x, c.y), xytext=off, textcoords="offset points", fontsize=9, ha="center", arrowprops=dict(arrowstyle="-", color=INK, lw=0.7))
cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap="YlGnBu"), ax=ax, shrink=0.6, pad=0.01)
cb.set_label("AP when held out (trained on the other watersheds)"); cb.outline.set_visible(False)
ax.set_axis_off(); ax.set_title(f"{len(w)} watersheds, {w.area.sum()/1e6:,.0f} km²  ·  hatched: no NISAR, terrain model", fontsize=10, color=MUTED, loc="left")
save(fig, "mw_map.webp")

# ---- AP by input set, one dot per held-out watershed
sets = [("A_terrain", "topo", "Terrain"), ("A_terrain", "topo_hand", "+ height above stream"), ("A_terrain", "topo_gw", "+ height above stream\n+ soils"),
        ("B_all", "topo_nisar", "Terrain + NISAR"), ("B_all", "topo_s1", "Terrain + Sentinel-1"), ("B_all", "topo_s2", "Terrain + Sentinel-2"),
        ("B_all", "gw_s2", "Terrain, stream height,\nsoils, Sentinel-2"), ("B_all", "all_gw_s2", "Map model\n(everything)")]
fig, ax = plt.subplots(figsize=(7.2, 4.6), layout="constrained")
for i, (e, s, lab) in enumerate(sets):
    v = ap(e, s).dropna().values; y = len(sets) - 1 - i
    ax.scatter(v, y + np.random.default_rng(i).uniform(-0.16, 0.16, v.size), s=20, color=ACC, alpha=0.55, lw=0)
    ax.plot([np.median(v)] * 2, [y - 0.32, y + 0.32], color=INK, lw=2.2)
    ax.text(1.0, y, f"{np.median(v):.2f}", va="center", ha="right", fontsize=10, fontweight="bold")
ax.set_yticks(range(len(sets))); ax.set_yticklabels([s[2] for s in sets][::-1], color=INK)
ax.set_xlim(0, 1.0); ax.set_xlabel("AP on the held-out watershed (bar and number = median)"); ax.grid(axis="x", color=RULE, lw=0.6); ax.set_axisbelow(True)
ax.axhline(4.5, color=RULE, lw=1); ax.tick_params(length=0)
save(fig, "mw_lowo.webp")

# ---- LiDAR intensity: AP with and without
f = P / "reports/lowo/lowo_intensity_results.csv"
if f.exists():
    q = pd.read_csv(f, dtype={"huc12": str})
    pairs = [("C_terrain_int", "topo", "topo_int", "Terrain"), ("C_terrain_int", "topo_gw", "topo_gw_int", "Terrain + stream height + soils"), ("D_all_int", "all_gw_s2", "all_gw_s2_int", "Map model")]
    fig, axs = plt.subplots(1, 3, figsize=(7.6, 2.9), layout="constrained", sharex=True, sharey=True)
    for a, (e, s0, s1, lab) in zip(axs, pairs):
        A, B = (q[(q.exp == e) & (q.set == s)].set_index("huc12").ap for s in (s0, s1))
        d = pd.concat([A, B], axis=1, keys=["a", "b"]).dropna()
        a.plot([0, 1], [0, 1], color=MUTED, lw=0.8, ls="--"); a.scatter(d.a, d.b, s=22, color=ACC, alpha=0.7, lw=0)
        a.set_xlim(0, 1); a.set_ylim(0, 1); a.set_aspect("equal"); a.set_title(f"{lab}\nmedian change {np.median(d.b - d.a):+.3f}, up in {(d.b > d.a).sum()}/{len(d)}", fontsize=8.5, color=INK)
        a.set_xlabel("AP without intensity")
    axs[0].set_ylabel("AP with LiDAR intensity")
    save(fig, "mw_int.webp")
