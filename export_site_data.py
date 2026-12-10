"""Export what the website in docs/ needs from the Python model.

Run from the degree-days folder:   python export_site_data.py
It writes three files straight into docs/data, where the website reads them:
  model.json    the five model numbers, their uncertainty table, monthly normals, and
                a set of test cases so the website can prove it matches Python
  species.json  every moth with its name, group and sightings per month
  guide.json    the family descriptions (only if they are found in nightlib.config)
Commit the changed files and GitHub Pages serves the new numbers.
"""
import json
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")

from nightlib import config
from nightlib.model import change_with_ci, load_model, predict
from nightlib.species import load_species

OUT = Path(__file__).resolve().parent / "docs" / "data"
OUT.mkdir(parents=True, exist_ok=True)

# The five terms that change when you move away from the baseline day.
TERMS = ["temperature_2m_mean_anom", "temperature_2m_mean_anom:cool", "rainy",
         "cloud_cover_mean_anom", "moon"]

model, normals = load_model()

missing = [t for t in TERMS if t not in model.params.index]
if missing:
    print("Could not find these terms in the model:", missing)
    print("The model has:", list(model.params.index))
    raise SystemExit(1)

coefs = [float(model.params[t]) for t in TERMS]
cov = model.cov_params().loc[TERMS, TERMS].to_numpy().tolist()

# Test cases: the website must reproduce these numbers.
tests = []
for month in (1, 4, 7, 10):
    for temp_anom in (-6.0, 0.0, 5.0):
        for rainy in (0, 1):
            for cloud_anom in (-30.0, 0.0, 30.0):
                for moon in (0.0, 0.5, 1.0):
                    base = predict(model, month, 0.0, False, 0.0, 0.5)
                    pred = predict(model, month, temp_anom, bool(rainy), cloud_anom, moon)
                    row = {"month": month, "temp_anom": temp_anom, "rainy": rainy,
                           "cloud_anom": cloud_anom, "moon": moon,
                           "change": float(np.exp(pred - base) - 1)}
                    try:
                        _c, lo, hi = change_with_ci(model, month, temp_anom, bool(rainy),
                                                    cloud_anom, moon)
                        row["lo"], row["hi"] = float(np.ravel(lo)[0]), float(np.ravel(hi)[0])
                    except Exception:
                        pass
                    tests.append(row)

model_json = {
    "terms": TERMS,
    "coefs": coefs,
    "cov": cov,
    "z": 1.96,
    "cool_months": list(config.COOL),
    "shift_per_c": config.SHIFT_PER_C,
    "months": list(config.MONTHS),
    "normals": {str(m): {"temp_c": float(normals.loc[m, "temperature_2m_mean"]),
                         "cloud": float(normals.loc[m, "cloud_cover_mean"])}
                for m in range(1, 13)},
    "tests": tests,
}
(OUT / "model.json").write_text(json.dumps(model_json), encoding="utf-8")

piv, meta = load_species()
species = []
for sci in piv.index:
    species.append({
        "sci": sci,
        "name": str(meta.loc[sci, "name"]),
        "family": str(meta.loc[sci, "family"]),
        "group": str(meta.loc[sci, "group"]),
        "counts": [float(piv.loc[sci, m]) for m in range(1, 13)],
    })
(OUT / "species.json").write_text(json.dumps(species), encoding="utf-8")

guide = {k: getattr(config, k) for k in ("FAMILY_NAMES", "FIELD_GUIDE", "FIELD_GUIDE_NOTE")
         if hasattr(config, k)}
(OUT / "guide.json").write_text(json.dumps(guide, default=str), encoding="utf-8")

print(f"Wrote {len(tests)} test cases, {len(species)} species and {len(guide)} guide parts "
      f"to {OUT.resolve()}")
print("Model terms and numbers:")
for t, c in zip(TERMS, coefs):
    print(f"  {t:35s} {c:+.5f}")
