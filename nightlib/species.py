import numpy as np
import pandas as pd
import requests
import streamlit as st

from .config import FAMILY_CSV, FAMILY_NAMES, INAT, LICENSES, SPECIES_CSV


@st.cache_data
def load_species():
    d = pd.read_csv(SPECIES_CSV)
    f = pd.read_csv(FAMILY_CSV)
    d = d.merge(f, on="species", how="left")
    d["name"] = d["common_name"].fillna(d["species"])
    piv = d.pivot_table(index="species", columns="month",
                        values="count", aggfunc="sum").fillna(0)
    meta = d.drop_duplicates("species").set_index("species")[["name", "family"]]
    meta["family"] = meta["family"].fillna("Other")
    meta["group"] = meta["family"].map(FAMILY_NAMES).fillna(meta["family"])
    return piv, meta


def likely_out(piv, meta, month, shift, names, n):
    sub = piv.loc[piv.index.isin(names)]
    if sub.empty:
        return []
    pos = (month - 1) + shift
    lo = int(np.floor(pos))
    frac = pos - lo
    a = sub[(lo % 12) + 1]
    b = sub[((lo + 1) % 12) + 1]
    score = (a * (1 - frac) + b * frac).sort_values(ascending=False).head(n)
    out = []
    for sp, s in score.items():
        row = piv.loc[sp]
        mx = row.max()
        cur, nxt, prv = row[month], row[month % 12 + 1], row[(month - 2) % 12 + 1]
        if mx == 0:
            tag = "resting"
        elif cur >= 0.8 * mx:
            tag = "peaking"
        elif cur < 0.15 * mx:
            tag = "building" if nxt > cur * 2 else "resting"
        elif nxt > cur * 1.3:
            tag = "building"
        elif prv > cur * 1.3:
            tag = "fading"
        else:
            tag = "in flight"
        out.append((meta.loc[sp, "name"], sp, meta.loc[sp, "group"], tag))
    return out


@st.cache_data(ttl=86400, show_spinner=False)
def species_photo(sci):
    """An openly licensed photo from iNaturalist, or a record saying none was found."""
    r = requests.get(f"{INAT}/taxa", params={"q": sci, "rank": "species", "per_page": 5},
                     timeout=20)
    r.raise_for_status()
    match = next((t for t in r.json()["results"] if t["name"] == sci), None)
    if not match:
        return None
    r = requests.get(f"{INAT}/taxa/{match['id']}", timeout=20)
    r.raise_for_status()
    taxon = r.json()["results"][0]
    photos = []
    if taxon.get("default_photo"):
        photos.append(taxon["default_photo"])
    photos += [tp["photo"] for tp in taxon.get("taxon_photos", []) if tp.get("photo")]
    for p in photos:
        code = (p.get("license_code") or "").lower()
        if code in LICENSES and p.get("medium_url"):
            return {"url": p["medium_url"], "attribution": p.get("attribution", ""),
                    "license": code, "id": p.get("id"), "taxon_id": match["id"]}
    return {"url": None, "taxon_id": match["id"]}