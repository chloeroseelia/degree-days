from datetime import date

import requests
import streamlit as st

from .config import OPEN_METEO


@st.cache_data(ttl=1800, show_spinner=False)
def get_forecast():
    """Next 7 days for central DFW from Open-Meteo. Raises on network problems."""
    base_vars = ["temperature_2m_mean", "temperature_2m_max", "temperature_2m_min",
                 "precipitation_sum"]
    d = None
    for extra in (["cloud_cover_mean"], []):
        r = requests.get(OPEN_METEO, params={
            "latitude": 32.8, "longitude": -97.0,
            "daily": ",".join(base_vars + extra),
            "timezone": "America/Chicago", "forecast_days": 7}, timeout=20)
        if r.ok:
            d = r.json()["daily"]
            break
    if d is None:
        r.raise_for_status()

    def val(key, i):
        arr = d.get(key)
        return arr[i] if arr and arr[i] is not None else None

    days = []
    for i, ds in enumerate(d["time"]):
        tmean = val("temperature_2m_mean", i)
        if tmean is None:
            tmax, tmin = val("temperature_2m_max", i), val("temperature_2m_min", i)
            if tmax is not None and tmin is not None:
                tmean = (tmax + tmin) / 2
        if tmean is None:
            continue
        days.append({"date": date.fromisoformat(ds), "temp_c": float(tmean),
                     "cloud": val("cloud_cover_mean", i), "precip": val("precipitation_sum", i)})
    return days