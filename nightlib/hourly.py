"""Hour-by-hour temperature for the next week, from Open-Meteo."""
from datetime import datetime

import requests
import streamlit as st

from nightlib.config import OPEN_METEO


@st.cache_data(ttl=1800, show_spinner=False)
def get_hourly():
    """A list of (local datetime, temperature in C) for central DFW. Raises on network problems."""
    r = requests.get(OPEN_METEO, params={
        "latitude": 32.8, "longitude": -97.0, "hourly": "temperature_2m",
        "timezone": "America/Chicago", "forecast_days": 8}, timeout=20)
    r.raise_for_status()
    h = r.json()["hourly"]
    return [(datetime.fromisoformat(t), float(v))
            for t, v in zip(h["time"], h["temperature_2m"]) if v is not None]
