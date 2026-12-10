"""Read ATL13 segments in TN, assign to SWOT-defined reservoirs (union of Jan prior-lake polygons per p_res_id)."""
import glob, os, h5py, numpy as np, pandas as pd, geopandas as gpd
cols = ["segment_lat","segment_lon","ht_ortho","ht_water_surf","stdev_water_surf","err_ht_water_surf","ice_flag",
        "qf_bckgrd","qf_cloud","qf_ice","qf_iwp","qf_ht_adj","qf_stdev_lseg","qf_subsurf_anomaly","qf_bias_em",
        "qf_lseg_length","qf_sseg_length","inland_water_body_id","inland_water_body_type","significant_wave_ht",
        "segment_full_sat_fract","water_depth","sseg_mean_time"]
bb = (-90.4, 34.9, -81.6, 36.7)
rows = []
for f in sorted(glob.glob("data/icesat2_atl13/2025-01/*.h5")):
    with h5py.File(f) as h:
        epoch = h["ancillary_data/atlas_sdp_gps_epoch"][0]
        for b in ["gt1l","gt1r","gt2l","gt2r","gt3l","gt3r"]:
            if b not in h or "segment_lat" not in h[b]: continue
            lat = h[b]["segment_lat"][:]; lon = h[b]["segment_lon"][:]
            m = (lat>bb[1])&(lat<bb[3])&(lon>bb[0])&(lon<bb[2])
            if not m.any(): continue
            d = {c: h[b][c][:][m] for c in cols}
            d["time"] = pd.to_datetime(d["sseg_mean_time"] + epoch + 315964800 - 18, unit="s")  # GPS->UTC (18 s leap)
            d["beam"] = b; d["granule"] = os.path.basename(f); rows.append(pd.DataFrame(d))
a = pd.concat(rows, ignore_index=True)
pts = gpd.GeoDataFrame(a, geometry=gpd.points_from_xy(a.segment_lon, a.segment_lat), crs=4326)
sw = gpd.read_parquet("data/tn_reservoirs_2025-01.parquet")
res = sw.dissolve("p_res_id").reset_index()[["p_res_id","geometry"]]
names = sw.assign(n=sw.lake_name.replace("no_data",np.nan).str.split(";").str[0].str.title()).dropna(subset=["n"]).groupby("p_res_id").n.first()
res["name"] = res.p_res_id.map(names).fillna("GRanD " + res.p_res_id.astype(str))
# ICESat-2 footprint ~11 m, SWOT edge pixels uncertain: buffer 100 m (~0.001 deg) so shoreline-adjacent segments join
res_b = res.copy(); res_b["geometry"] = res.geometry.buffer(0.001)
j = gpd.sjoin(pts, res_b[["p_res_id","name","geometry"]], predicate="within").drop(columns="index_right")
j.to_parquet("data/tn_atl13_2025-01.parquet")
print(len(pts), "segments in TN bbox;", len(j), "inside SWOT reservoir outlines;", j.p_res_id.nunique(), "reservoirs")
for c in ["ice_flag","qf_bckgrd","qf_cloud","qf_ice","qf_iwp","qf_ht_adj","qf_stdev_lseg","qf_subsurf_anomaly","qf_bias_em","qf_lseg_length","qf_sseg_length","inland_water_body_type"]:
    print(c, j[c].value_counts().to_dict())
print(j[["ht_ortho","stdev_water_surf","significant_wave_ht","segment_full_sat_fract"]].describe().to_string())
print(j.groupby("name").size().sort_values(ascending=False).to_string())
