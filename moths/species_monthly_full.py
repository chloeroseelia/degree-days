import time
import requests
import pandas as pd

BASE = "https://api.inaturalist.org/v1"
BOX = {"swlat": 32.5, "swlng": -97.6, "nelat": 33.4, "nelng": -96.5}
LEPIDOPTERA, BUTTERFLIES = 47157, 47224
COMMON = {"d1": "2020-01-01", "d2": "2025-12-31", "quality_grade": "research"}

# 1. The 80 most-photographed moth species overall, with their family
r = requests.get(f"{BASE}/observations/species_counts", params={
    **BOX, **COMMON, "taxon_id": LEPIDOPTERA, "without_taxon_id": BUTTERFLIES,
    "per_page": 80}, timeout=60)
r.raise_for_status()
species = [(i["taxon"]["id"], i["taxon"]["name"],
            i["taxon"].get("preferred_common_name")) for i in r.json()["results"]]
time.sleep(1)

# 2. Each species' count in each month
rows = []
for n, (tid, name, common) in enumerate(species, 1):
    r = requests.get(f"{BASE}/observations/histogram", params={
        **BOX, **COMMON, "taxon_id": tid, "interval": "month_of_year"}, timeout=60)
    r.raise_for_status()
    counts = r.json()["results"]["month_of_year"]
    for m in range(1, 13):
        rows.append({"species": name, "common_name": common,
                     "month": m, "count": counts.get(str(m), 0)})
    time.sleep(1)
    if n % 10 == 0:
        print(f"{n}/{len(species)} species done")

df = pd.DataFrame(rows)
df.to_csv("species_monthly_full.csv", index=False)
print("\nSaved species_monthly_full.csv")
print(df.groupby("species")["count"].sum().sort_values(ascending=False).head(10))