import time
import requests
import pandas as pd

BASE = "https://api.inaturalist.org/v1"

df = pd.read_csv("species_monthly_full.csv")
names = df["species"].unique()

rows = []
for n, name in enumerate(names, 1):
    family = None
    try:
        r = requests.get(f"{BASE}/taxa", params={"q": name, "rank": "species"}, timeout=30)
        r.raise_for_status()
        match = next((t for t in r.json()["results"] if t["name"] == name), None)
        time.sleep(1)
        if match:
            r = requests.get(f"{BASE}/taxa/{match['id']}", timeout=30)
            r.raise_for_status()
            taxon = r.json()["results"][0]
            for a in taxon.get("ancestors", []):
                if a["rank"] == "family":
                    family = a["name"]
            time.sleep(1)
    except requests.RequestException as e:
        print("Problem with", name, e)
    rows.append({"species": name, "family": family})
    if n % 10 == 0:
        print(f"{n}/{len(names)} done")

out = pd.DataFrame(rows)
out.to_csv("species_families.csv", index=False)
print("\nSaved species_families.csv")
print(out["family"].value_counts(dropna=False))