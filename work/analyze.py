"""Quality-filter TN reservoir obs, aggregate monthly, map. usage: analyze.py <glob of parquet> <outdir>"""
import sys, glob, numpy as np, pandas as pd, geopandas as gpd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt, contextily as cx
files = sorted(glob.glob(sys.argv[1])); out = sys.argv[2]
g = pd.concat([gpd.read_parquet(f) for f in files], ignore_index=True)
g = gpd.GeoDataFrame(g, crs=4326)
g["month"] = pd.to_datetime(g.time_str, errors="coerce").dt.strftime("%Y-%m")
g = g[g.month.str.startswith("2025", na=False)]
# --- quality filter (SWOT LakeSP product guidance) ---
ok = (g.quality_f <= 1) & (g.partial_f == 0) & (g.wse > -1e6) & (g.area_total > 0) \
   & (g.dark_frac <= 0.5) & (g.xtrk_dist.abs().between(10e3, 60e3)) & (g.ice_clim_f != 2) \
   & (g.wse_u < 1.0)
print(f"obs total {len(g)}  kept {ok.sum()}")
print("failed by criterion:", {k:int((~v).sum()) for k,v in {
 "quality_f<=1":g.quality_f<=1,"partial_f==0":g.partial_f==0,"wse valid":g.wse>-1e6,
 "dark_frac<=0.5":g.dark_frac<=0.5,"xtrk 10-60km":g.xtrk_dist.abs().between(10e3,60e3),
 "not ice-covered":g.ice_clim_f!=2,"wse_u<1m":g.wse_u<1.0}.items()})
f = g[ok].copy()
f["name"] = f.lake_name.replace("no_data", np.nan).str.split(";").str[0].str.title()
names = f.groupby("p_res_id").name.agg(lambda s: s.dropna().iloc[0] if s.notna().any() else None)
f["name"] = f.p_res_id.map(names).fillna("GRanD " + f.p_res_id.astype(str))
# A reservoir (p_res_id) is split into many Prior-lake units (lake_id). Aggregate per unit-month first,
# then sum area / area-weight height per reservoir. Coverage = prior area of units observed this month
# divided by prior area of all units of that reservoir seen in any 2025 observation (lower-bound estimate).
unit = f.groupby(["p_res_id","name","lake_id","month"]).agg(
    wse=("wse","median"), area=("area_total","median"), n_obs=("wse","size"), p_ref_area=("p_ref_area","first"),
    p_ref_wse=("p_ref_wse","first")).reset_index()
all_units = g.drop_duplicates("lake_id").groupby("p_res_id").p_ref_area.sum()
def agg(d, res_id):
    w = d.area
    ref = d.p_ref_wse.where(d.p_ref_wse > -1e6)  # drop fill values
    return dict(wse_m=np.average(d.wse, weights=w), area_km2=w.sum(), n_units=len(d), n_obs=int(d.n_obs.sum()),
                coverage=min(1.0, d.p_ref_area.sum() / all_units[res_id]),
                prior_ref_wse_m=np.average(ref.fillna(ref.mean()), weights=w) if ref.notna().any() else np.nan)
mon = pd.DataFrame([dict(p_res_id=k[0], name=k[1], month=k[2], **agg(d, k[0]))
                    for k, d in unit.groupby(["p_res_id","name","month"])])
mon.to_csv(f"{out}/tn_reservoir_monthly_2025.csv", index=False, float_format="%.4f")
print(mon.groupby("month").agg(reservoirs=("p_res_id","nunique"), obs=("n_obs","sum")).to_string())
# --- map: latest-month polygons coloured by monthly median height vs prior-lake reference ---
tn = gpd.read_file("data/boundaries/tn_src/cb_2023_us_state_20m.shp").query("STUSPS=='TN'").to_crs(4326)
for month, mm in mon.groupby("month"):
    sub = f[f.month == month]
    geom = sub.sort_values("time_str").groupby("p_res_id").geometry.last()
    gm = gpd.GeoDataFrame(mm.set_index("p_res_id"), geometry=geom, crs=4326).dropna(subset=["geometry"])
    gm["geometry"] = gm.geometry.intersection(tn.geometry.iloc[0])  # border reservoirs: keep the TN part
    gm = gm[~gm.geometry.is_empty]
    fig, ax = plt.subplots(figsize=(13, 6))
    tn.boundary.plot(ax=ax, color="k", lw=1)
    gm.plot(ax=ax, color="none", edgecolor="none")
    # polygons are small at state scale: draw outline + marker sized by area
    gm.boundary.plot(ax=ax, color="tab:blue", lw=0.6)
    cen = gm.geometry.representative_point()
    sc = ax.scatter(cen.x, cen.y, s=20 + gm.area_km2 * 3, c=gm.wse_m, cmap="viridis",
                    edgecolor="w", lw=0.8, zorder=5, alpha=0.9)
    for (x, y), n, a in zip(zip(cen.x, cen.y), gm.name, gm.area_km2):
        if a > 5: ax.annotate(n.replace(" Lake","").replace("Lake ",""), (x, y), fontsize=7, xytext=(5,5), textcoords="offset points")
    cb = fig.colorbar(sc, ax=ax, shrink=0.8); cb.set_label("Area-weighted water-surface elevation (m, geoid)")
    for a in (10, 100, 400): ax.scatter([], [], s=20 + a*3, c="gray", label=f"{a} km²")
    ax.legend(title="Total area", loc="lower left", labelspacing=1.2, borderpad=1)
    try: cx.add_basemap(ax, crs=4326, source=cx.providers.Esri.WorldGrayCanvas, zoom=7)
    except Exception as e: print("basemap skipped:", e)
    ax.set_title(f"Tennessee reservoirs — SWOT HR LakeSP (v D), quality-filtered, {month}\n{len(gm)} reservoirs")
    ax.set_xlim(-90.5, -81.5); ax.set_ylim(34.9, 36.8); ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    fig.tight_layout(); fig.savefig(f"{out}/tn_reservoirs_map_{month}.png", dpi=150); plt.close(fig)
