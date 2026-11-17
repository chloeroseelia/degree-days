import time
import requests
import pandas as pd

BASE = "https://api.inaturalist.org/v1"
BOX = {"swlat": 32.5, "swlng": -97.6, "nelat": 33.4, "nelng": -96.5}
LEPIDOPTERA, BUTTERFLIES = 47157, 47224

rows = []
for m in range(1, 13):
    params = {**BOX, "taxon_id": LEPIDOPTERA, "without_taxon_id": BUTTERFLIES,
              "quality_grade": "research", "d1": "2020-01-01", "d2": "2025-12-31",
              "month": m, "per_page": 60}
    r = requests.get(f"{BASE}/observations/species_counts", params=params, timeout=60)
    r.raise_for_status()
    for item in r.json()["results"]:
        t = item["taxon"]
        rows.append({"month": m, "species": t["name"],
                     "common_name": t.get("preferred_common_name"),
                     "count": item["count"]})
    time.sleep(1)

    tot = requests.get(f"{BASE}/observations", params={**params, "per_page": 1}, timeout=60)
    tot.raise_for_status()
    for row in rows:
        if row["month"] == m:
            row["month_total"] = tot.json()["total_results"]
    time.sleep(1)
    print("Month", m, "done")

df = pd.DataFrame(rows)
df.to_csv("species_by_month.csv", index=False)

for m in range(1, 13):
    top = df[df["month"] == m].head(5)
    print(f"\nMonth {m}:")
    for _, r in top.iterrows():
        print(f"  {r['count']:5d}  {r['common_name'] or '-'} ({r['species']})")