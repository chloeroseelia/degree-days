import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import streamlit as st
from patsy import dmatrix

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
    # The estimates are the same as before. The standard errors now allow for neighboring
    # days being alike, which makes the ranges honest.
    model = smf.ols(
        "log_share ~ temperature_2m_mean_anom + temperature_2m_mean_anom:cool + rainy"
        " + cloud_cover_mean_anom + moon + weekend + C(year) + C(month)",
        data=clean,
    ).fit(cov_type="HAC", cov_kwds={"maxlags": 7})
    return model, normals


def _rows(month, temp_anoms, rainy, cloud_anom, moon):
    return pd.DataFrame({
        "month": month,
        "year": 2025,
        "weekend": 0,
        "cool": int(month in COOL),
        "temperature_2m_mean_anom": np.atleast_1d(np.asarray(temp_anoms, dtype=float)),
        "rainy": int(rainy),
        "cloud_cover_mean_anom": cloud_anom,
        "moon": moon,
    })


def predict(model, month, temp_anom_c, rainy, cloud_anom, moon):
    row = _rows(month, [temp_anom_c], rainy, cloud_anom, moon)
    return float(model.predict(row).iloc[0])


def change_with_ci(model, month, temp_anoms, rainy, cloud_anom, moon, z=1.96):
    """Change versus a typical day, with a 95% range, for one or many temperature values."""
    info = model.model.data.design_info
    x1 = np.asarray(dmatrix(info, _rows(month, temp_anoms, rainy, cloud_anom, moon)))
    x0 = np.asarray(dmatrix(info, _rows(month, [0.0], False, 0.0, 0.5)))
    d = x1 - x0
    est = d @ np.asarray(model.params)
    cov = np.asarray(model.cov_params())
    se = np.sqrt(np.einsum("ij,jk,ik->i", d, cov, d))
    return np.exp(est) - 1, np.exp(est - z * se) - 1, np.exp(est + z * se) - 1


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