import time
import requests
import pandas as pd

BASE = "https://api.inaturalist.org/v1"
# Rough bounding box around Dallas-Fort Worth
BOX = {"swlat": 32.5, "swlng": -97.6, "nelat": 33.4, "nelng": -96.5}

def taxon_id(name, rank):
    r = requests.get(f"{BASE}/taxa", params={"q": name, "rank": rank}, timeout=30)
    r.raise_for_status()
    top = r.json()["results"][0]
    print(f"Matched {name!r} -> {top['name']} (id {top['id']})")
    return top["id"]

def daily(**extra):
    params = {
        **BOX,
        "d1": "2020-01-01",
        "d2": "2025-12-31",
        "interval": "day",
        "date_field": "observed",
    }
    params.update(extra)
    r = requests.get(f"{BASE}/observations/histogram", params=params, timeout=60)
    r.raise_for_status()
    time.sleep(1)
    return r.json()["results"]["day"]

lepidoptera = taxon_id("Lepidoptera", "order")
butterflies = taxon_id("Papilionoidea", "superfamily")

moths = daily(taxon_id=lepidoptera, without_taxon_id=butterflies)
everything = daily()

df = pd.DataFrame({"moths": pd.Series(moths), "all_obs": pd.Series(everything)})
df.index = pd.to_datetime(df.index)
df = df.fillna(0).astype(int).sort_index()
df["moth_share"] = df["moths"] / df["all_obs"].clip(lower=1)

df.to_csv("moth_daily_dfw.csv", index_label="date")
print(df.describe())
print(df.sort_values("moths", ascending=False).head(10))
