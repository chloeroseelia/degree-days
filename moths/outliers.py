import time
import requests
import pandas as pd

BASE = "https://api.inaturalist.org/v1"
BOX = {"swlat": 32.5, "swlng": -97.6, "nelat": 33.4, "nelng": -96.5}
LEPIDOPTERA, BUTTERFLIES = 47157, 47224

dates = ["2024-10-18", "2023-08-04", "2021-05-15", "2023-06-17", "2022-10-08",
         "2020-09-18", "2025-09-13", "2024-03-30", "2021-08-13", "2025-10-21",
         "2025-09-12", "2025-10-01", "2025-08-09", "2025-08-13", "2025-07-03"]

for d in dates:
    r = requests.get(f"{BASE}/observations/observers", params={
        **BOX, "taxon_id": LEPIDOPTERA, "without_taxon_id": BUTTERFLIES,
        "d1": d, "d2": d, "per_page": 3}, timeout=60)
    r.raise_for_status()
    data = r.json()
    top = [(u["user"]["login"], u["observation_count"]) for u in data["results"]]
    print(d, pd.Timestamp(d).day_name(), "| observers:", data["total_results"], "| top:", top)
    time.sleep(1)