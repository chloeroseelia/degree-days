import time
import requests

BASE = "https://api.inaturalist.org/v1"
BOX = {"swlat": 32.5, "swlng": -97.6, "nelat": 33.4, "nelng": -96.5}
LEPIDOPTERA, BUTTERFLIES = 47157, 47224

FAMILIES = ["Noctuidae", "Erebidae", "Geometridae", "Sphingidae",
            "Saturniidae", "Crambidae", "Notodontidae", "Pyralidae", "Arctiinae"]

def family_id(name):
    r = requests.get(f"{BASE}/taxa", params={"q": name}, timeout=30)
    r.raise_for_status()
    time.sleep(1)
    for t in r.json()["results"]:
        if t["name"] == name:
            return t["id"], t["rank"]
    return None, None

print("Moth groups in the DFW box, 2020-2025 (all observations)\n")
for name in FAMILIES:
    tid, rank = family_id(name)
    if tid is None:
        print(f"{name}: not found")
        continue
    r = requests.get(f"{BASE}/observations", params={
        **BOX, "taxon_id": tid, "d1": "2020-01-01", "d2": "2025-12-31",
        "per_page": 1}, timeout=60)
    r.raise_for_status()
    print(f"{name} ({rank}): {r.json()['total_results']}")
    time.sleep(1)

print("\nTop 25 moth species in DFW:")
r = requests.get(f"{BASE}/observations/species_counts", params={
    **BOX, "taxon_id": LEPIDOPTERA, "without_taxon_id": BUTTERFLIES,
    "d1": "2020-01-01", "d2": "2025-12-31", "per_page": 25}, timeout=60)
r.raise_for_status()
for item in r.json()["results"]:
    t = item["taxon"]
    print(f'{item["count"]:6d}  {t.get("preferred_common_name") or "-"}  ({t["name"]})')