import sys, earthaccess
month, out = sys.argv[1], sys.argv[2]
y, m = map(int, month.split("-"))
end = f"{y}-{m+1:02d}-01" if m < 12 else f"{y+1}-01-01"
earthaccess.login(strategy="netrc")
g = earthaccess.search_data(short_name="SWOT_L2_HR_LakeSP_D", temporal=(f"{month}-01", end),
    bounding_box=(-90.4, 34.9, -81.6, 36.7), granule_name="*Prior*")
print(len(g), "granules")
earthaccess.download(g, out, pqdm_kwargs={"disable": True})
