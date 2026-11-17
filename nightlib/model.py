import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import streamlit as st

from .config import COOL, DATA, SYNODIC
from .moon import moon_illum, moon_phase


@st.cache_resource
def load_model():
    df = pd.read_csv(DATA, parse_dates=["date"]).set_index("date")

    md = df.index.month * 100 + df.index.day
    df["event"] = ((md >= 422) & (md <= 505)) | ((md >= 717) & (md <= 731))
    df["month"] = df.index.month
    df["year"] = df.index.year
    df["cool"] = df["month"].isin(COOL).astype(int)
    df["weekend"] = df.index.day_of_week.isin([4, 5]).astype(int)
    df["rainy"] = (df["precipitation_sum"] >= 1).astype(int)

    normals = df.groupby("month")[["temperature_2m_mean", "cloud_cover_mean"]].mean()
    for c in ["temperature_2m_mean", "cloud_cover_mean"]:
        df[c + "_anom"] = df[c] - df.groupby("month")[c].transform("mean")

    ref = pd.Timestamp("2000-01-06 18:14")
    phase = (((df.index - ref).total_seconds() / 86400) % SYNODIC) / SYNODIC
    df["moon"] = (1 - np.cos(2 * np.pi * phase)) / 2
    df["log_share"] = np.log(df["moth_share"] + 0.01)

    clean = df[~df["event"]]
    model = smf.ols(
        "log_share ~ temperature_2m_mean_anom + temperature_2m_mean_anom:cool + rainy"
        " + cloud_cover_mean_anom + moon + weekend + C(year) + C(month)",
        data=clean,
    ).fit()
    return model, normals


def predict(model, month, temp_anom_c, rainy, cloud_anom, moon):
    row = pd.DataFrame([{
        "month": month,
        "year": 2025,
        "weekend": 0,
        "cool": int(month in COOL),
        "temperature_2m_mean_anom": temp_anom_c,
        "rainy": int(rainy),
        "cloud_cover_mean_anom": cloud_anom,
        "moon": moon,
    }])
    return float(model.predict(row).iloc[0])


def night_stats(model, normals, fc):
    """The model's prediction for each forecast night."""
    out = []
    for d in fc:
        m = d["date"].month
        t_anom = d["temp_c"] - normals.loc[m, "temperature_2m_mean"]
        cl = d["cloud"]
        cl_anom = (cl - normals.loc[m, "cloud_cover_mean"]) if cl is not None else 0.0
        rainy = (d["precip"] or 0) >= 1
        ph = moon_phase(d["date"])
        base_m = predict(model, m, 0.0, False, 0.0, 0.5)
        chg = float(np.exp(predict(model, m, t_anom, rainy, cl_anom, moon_illum(ph)) - base_m) - 1)
        out.append({**d, "rainy": rainy, "ph": ph, "chg": chg})
    return out