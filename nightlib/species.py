import pandas as pd

from .config import FAMILY_CSV, FAMILY_NAMES, SPECIES_CSV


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

