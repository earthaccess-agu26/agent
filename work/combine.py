"""Quality-filter ATL13, monthly per-reservoir height, compare with SWOT (Jan 2025), make combined map."""
import numpy as np, pandas as pd, geopandas as gpd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt, contextily as cx
a = gpd.read_parquet("data/tn_atl13_2025-01.parquet")
ok = (a.ht_ortho.abs() < 1e4) & (a.stdev_water_surf < 1.0) & (a.qf_lseg_length == 0) & (a.qf_stdev_lseg == 0)
print(f"ATL13 segments in reservoirs {len(a)}  kept {ok.sum()}")
f = a[ok].copy(); f["pass_id"] = f.granule + "_" + f.beam
# median per pass-beam first so long tracks don't dominate, then median across passes
pb = f.groupby(["p_res_id","name","pass_id"]).agg(ht=("ht_ortho","median"), n_seg=("ht_ortho","size")).reset_index()
ic = pb.groupby(["p_res_id","name"]).agg(icesat2_ht_m=("ht","median"), icesat2_ht_std_m=("ht","std"),
        icesat2_n_tracks=("ht","size"), icesat2_n_segments=("n_seg","sum")).reset_index()
sw = pd.read_csv("work/outputs/tn_reservoir_monthly_2025.csv")
sw = sw[sw.month == "2025-01"].rename(columns={"wse_m":"swot_wse_m","area_km2":"swot_area_km2","n_obs":"swot_n_obs","coverage":"swot_coverage"})
# --- relaxed SWOT height (height only): quality_f<=2, partial coverage allowed; other criteria unchanged ---
raw = gpd.read_parquet("data/tn_reservoirs_2025-01.parquet")
rk = raw[(raw.quality_f <= 2) & (raw.wse > -1e6) & (raw.area_total > 0) & (raw.dark_frac <= 0.5)
         & raw.xtrk_dist.abs().between(10e3, 60e3) & (raw.ice_clim_f != 2) & (raw.wse_u < 1.0)]
ru = rk.groupby(["p_res_id","lake_id"]).agg(wse=("wse","median"), area=("area_total","median"), n=("wse","size")).reset_index()
rel = ru.groupby("p_res_id").apply(lambda d: pd.Series(dict(swot_wse_relaxed_m=np.average(d.wse, weights=d.area),
        swot_relaxed_n_obs=d.n.sum(), swot_relaxed_partial_obs=int(rk[rk.p_res_id==d.name].partial_f.sum()))), include_groups=False).reset_index()
print("SWOT relaxed: kept", len(rk), "of", len(raw), "obs;", rel.p_res_id.nunique(), "reservoirs (strict:", sw.p_res_id.nunique(), ")")
m = sw[["p_res_id","name","swot_wse_m","swot_area_km2","swot_n_obs","swot_coverage"]].merge(
    ic.drop(columns="name"), on="p_res_id", how="outer").merge(rel, on="p_res_id", how="outer")
m["name"] = m["name"].fillna(m.p_res_id.map(ic.set_index("p_res_id")["name"]))
m["swot_ht_best_m"] = m.swot_wse_m.fillna(m.swot_wse_relaxed_m)   # strict if available, else relaxed
m["diff_icesat2_minus_swot_m"] = m.icesat2_ht_m - m.swot_ht_best_m
m["name"] = m["name"].fillna(m.p_res_id.map(raw.assign(n=raw.lake_name.replace("no_data",np.nan).str.split(";").str[0].str.title()).dropna(subset=["n"]).groupby("p_res_id").n.first())).fillna("GRanD " + m.p_res_id.astype(str))
m.insert(2, "month", "2025-01")
m.to_csv("work/outputs/tn_reservoir_2025-01_swot_icesat2.csv", index=False, float_format="%.4f")
print(m.dropna(subset=["icesat2_ht_m"]).to_string())
# ---- figure ----
tn = gpd.read_file("data/boundaries/tn_src/cb_2023_us_state_20m.shp").query("STUSPS=='TN'").to_crs(4326)
sg = gpd.read_parquet("data/tn_reservoirs_2025-01.parquet")
cen = sg.dissolve("p_res_id").geometry.representative_point().rename("pt")
cen = cen.intersection(tn.geometry.iloc[0]).where(lambda s: ~s.is_empty, cen)   # (border lakes: point may lie in KY)
sub = sg[sg.p_res_id.isin(sw.p_res_id)]
big = gpd.GeoSeries(sub.dissolve("p_res_id").geometry.intersection(tn.geometry.iloc[0]), crs=4326).representative_point()
sw = sw.set_index("p_res_id"); big = big.reindex(sw.index)
vmin, vmax = sw.swot_wse_m.min(), sw.swot_wse_m.max()
fig, (ax, bx) = plt.subplots(1, 2, figsize=(17, 6.5), gridspec_kw=dict(width_ratios=[2.3, 1]))
tn.boundary.plot(ax=ax, color="k", lw=1)
sc = ax.scatter(big.x, big.y, s=20 + sw.swot_area_km2 * 3, c=sw.swot_wse_m, cmap="viridis", vmin=vmin, vmax=vmax,
                edgecolor="w", lw=0.8, zorder=5, alpha=0.9)
# relaxed-only reservoirs: open diamonds at fixed size (area not reported: partial coverage), coloured by relaxed height
ro = rel[~rel.p_res_id.isin(sw.index)].set_index("p_res_id")
rpt = gpd.GeoSeries(sg[sg.p_res_id.isin(ro.index)].dissolve("p_res_id").geometry.intersection(tn.geometry.iloc[0]), crs=4326).representative_point().reindex(ro.index)
ax.scatter(rpt.x, rpt.y, s=70, c=ro.swot_wse_relaxed_m, cmap="viridis", vmin=vmin, vmax=vmax, marker="D", edgecolor="k", lw=1.2, zorder=5)
for (x, y), pid in zip(zip(rpt.x, rpt.y), ro.index):
    n = m.set_index("p_res_id").name.get(pid, str(pid)); ax.annotate(n.replace(" Lake","").replace("Lake ",""), (x, y), fontsize=7, xytext=(6,-10), textcoords="offset points", style="italic")
ax.scatter(f.segment_lon, f.segment_lat, s=6, c=f.ht_ortho, cmap="viridis", vmin=vmin, vmax=vmax,
           marker="^", edgecolor="k", lw=0.25, zorder=6)
for (x, y), n, ar in zip(zip(big.x, big.y), sw.name, sw.swot_area_km2):
    if ar > 5: ax.annotate(n.replace(" Lake","").replace("Lake ",""), (x, y), fontsize=7, xytext=(6,6), textcoords="offset points")
cb = fig.colorbar(sc, ax=ax, shrink=0.8, pad=0.01); cb.set_label("Water-surface elevation (m, EGM2008 geoid)")
for ar in (10, 100, 400): ax.scatter([], [], s=20 + ar*3, c="gray", label=f"SWOT area {ar} km²")
ax.scatter([], [], marker="D", s=70, c="white", edgecolor="k", lw=1.2, label="SWOT relaxed-filter height only (no area)")
ax.scatter([], [], marker="^", s=20, c="gray", edgecolor="k", label="ICESat-2 ATL13 segments")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=8, frameon=False)
try: cx.add_basemap(ax, crs=4326, source=cx.providers.Esri.WorldGrayCanvas, zoom=7)
except Exception as e: print("basemap skipped:", e)
ax.set_xlim(-90.5, -81.5); ax.set_ylim(34.9, 36.8)
ax.set_title(f"Tennessee reservoirs, January 2025\nSWOT LakeSP (circles: strict, {len(sw)}; diamonds: relaxed height only, {len(ro)}) and ICESat-2 ATL13 (triangles)")
ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
c = m.dropna(subset=["icesat2_ht_m","swot_ht_best_m"]).copy()
c["strict"] = c.swot_wse_m.notna()
for strict, grp in c.groupby("strict"):
    bx.errorbar(grp.swot_ht_best_m, grp.icesat2_ht_m, yerr=grp.icesat2_ht_std_m.fillna(0), fmt="o" if strict else "s", capsize=3,
                mfc="C0" if strict else "none", color="C0" if strict else "C1", label="SWOT strict filter" if strict else "SWOT relaxed (q<=2, partial ok)")
lim = [c[["swot_ht_best_m","icesat2_ht_m"]].min().min() - 10, c[["swot_ht_best_m","icesat2_ht_m"]].max().max() + 10]
bx.plot(lim, lim, "k--", lw=0.8); bx.legend(fontsize=8, loc="upper left")
for _, r in c.iterrows(): bx.annotate(r["name"].replace(" Lake",""), (r.swot_ht_best_m, r.icesat2_ht_m), fontsize=7, xytext=(4,-9), textcoords="offset points")
bx.set_xlabel("SWOT height (m)"); bx.set_ylabel("ICESat-2 median height (m)"); bx.set_title("Height agreement (dashed = 1:1)\nwhiskers: spread among tracks")
fig.tight_layout(); fig.savefig("work/outputs/tn_reservoirs_map_2025-01_swot_icesat2.png", dpi=150)
