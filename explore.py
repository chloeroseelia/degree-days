import time
import requests
import pandas as pd
import matplotlib.pyplot as plt

URL = "https://api.inaturalist.org/v1/observations"
ODONATA = 47792   # dragonflies and damselflies
TEXAS = 18        # iNaturalist place ID for Texas

months = []
counts = []
for m in range(1, 13):
    params = {
        "taxon_id": ODONATA,
        "place_id": TEXAS,
        "quality_grade": "research",
        "d1": "2020-01-01",
        "d2": "2025-12-31",
        "month": m,
        "per_page": 1,   # we only want the total count
    }
    r = requests.get(URL, params=params, timeout=30)
    r.raise_for_status()
    total = r.json()["total_results"]
    months.append(m)
    counts.append(total)
    print(f"Month {m}: {total} observations")
    time.sleep(1)  # be polite to the free API

df = pd.DataFrame({"month": months, "observations": counts})
df.to_csv("odonata_by_month.csv", index=False)

plt.figure(figsize=(9, 5))
plt.bar(df["month"], df["observations"], color="teal")
plt.xticks(range(1, 13), ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"])
plt.title("Texas dragonfly and damselfly observations by month (2020-2025)")
plt.ylabel("Research-grade observations")
plt.tight_layout()
plt.savefig("odonata_by_month.png")
plt.show()
