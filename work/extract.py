"""Extract Tennessee reservoir observations (Prior lakes with a GRanD id) from SWOT LakeSP zips.
usage: extract.py <zip_dir> <out.parquet>"""
import sys, glob, os, zipfile, tempfile, geopandas as gpd, pandas as pd
zdir, out = sys.argv[1:3]
tn = gpd.read_file("data/boundaries/tn_src/cb_2023_us_state_20m.shp")
tn = tn[tn.STUSPS == "TN"].to_crs(4326)
bb = tuple(tn.total_bounds)
keep = ["lake_id","obs_id","time_str","wse","wse_u","wse_std","area_total","area_tot_u","area_detct",
        "layovr_val","xtrk_dist","quality_f","qual_f_b","dark_frac","ice_clim_f","ice_dyn_f","partial_f",
        "xovr_cal_q","lake_name","p_res_id","p_lon","p_lat","p_ref_wse","p_ref_area","p_storage","geometry"]
parts = []
for z in sorted(glob.glob(os.path.join(zdir, "*.zip"))):
    with tempfile.TemporaryDirectory() as t:
        with zipfile.ZipFile(z) as zf:
            zf.extractall(t)  # zip members are flat shapefile parts
        shp = glob.glob(os.path.join(t, "*.shp"))[0]
        g = gpd.read_file(shp, bbox=bb, columns=[c for c in keep if c != "geometry"])
    g = g[g.p_res_id > 0]
    if g.empty: continue
    g = g[g.intersects(tn.geometry.iloc[0])].copy()
    g["granule"] = os.path.basename(z)
    parts.append(g)
    print(os.path.basename(z)[28:62], len(g), flush=True)
res = pd.concat(parts, ignore_index=True)
gpd.GeoDataFrame(res, crs=4326).to_parquet(out)
print("total", len(res), "reservoirs", res.p_res_id.nunique())
