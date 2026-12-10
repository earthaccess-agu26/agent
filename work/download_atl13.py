import earthaccess
earthaccess.login(strategy="netrc")
g=earthaccess.search_data(short_name="ATL13", temporal=("2025-01-01","2025-02-01"), bounding_box=(-90.4,34.9,-81.6,36.7))
earthaccess.download(g, "data/icesat2_atl13/2025-01", pqdm_kwargs={"disable": True})
