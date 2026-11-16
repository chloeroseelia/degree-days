from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import streamlit as st

DATA = Path(__file__).parent / "moths" / "moths_with_weather.csv"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


@st.cache_resource
def load_model():
    df = pd.read_csv(DATA, parse_dates=["date"]).set_index("date")

    md = df.index.month * 100 + df.index.day
    df["event"] = ((md >= 422) & (md <= 505)) | ((md >= 717) & (md <= 731))
    df["month"] = df.index.month
    df["year"] = df.index.year
    df["cool"] = df["month"].isin([10, 11, 12, 1, 2, 3, 4]).astype(int)
    df["weekend"] = df.index.day_of_week.isin([4, 5]).astype(int)
    df["rainy"] = (df["precipitation_sum"] >= 1).astype(int)

    # Normal conditions for each month, used to turn a forecast into an anomaly
    normals = df.groupby("month")[["temperature_2m_mean", "cloud_cover_mean"]].mean()
    for c in ["temperature_2m_mean", "cloud_cover_mean"]:
        df[c + "_anom"] = df[c] - df.groupby("month")[c].transform("mean")

    ref = pd.Timestamp("2000-01-06 18:14")
    phase = (((df.index - ref).total_seconds() / 86400) % 29.530588853) / 29.530588853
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
        "cool": int(month in [10, 11, 12, 1, 2, 3, 4]),
        "temperature_2m_mean_anom": temp_anom_c,
        "rainy": int(rainy),
        "cloud_cover_mean_anom": cloud_anom,
        "moon": moon,
    }])
    return float(model.predict(row).iloc[0])


st.set_page_config(page_title="Moth Night Forecast", page_icon="🦋")
st.title("What makes a good moth night in North Texas?")
st.write("Enter a forecast for the Dallas-Fort Worth area and see how moth "
         "sightings are expected to compare with a baseline day.")

model, normals = load_model()

col1, col2 = st.columns(2)
with col1:
    month_name = st.selectbox("Month", MONTHS, index=pd.Timestamp.today().month - 1)
    month = MONTHS.index(month_name) + 1
    normal_f = normals.loc[month, "temperature_2m_mean"] * 9 / 5 + 32
    temp_anom_f = st.slider(
        f"Temperature vs. normal (°F). Normal for {month_name} is about {normal_f:.0f}°F",
        -25, 25, 0)
    rainy = st.checkbox("Rain expected (1 mm or more)")
with col2:
    normal_cloud = normals.loc[month, "cloud_cover_mean"]
    cloud = st.slider(
        f"Cloud cover (%). Normal for {month_name} is about {normal_cloud:.0f}%",
        0, 100, int(round(normal_cloud)))
    moon = st.slider("Moon brightness (0 = new moon, 1 = full moon)", 0.0, 1.0, 0.5, 0.05)

pred = predict(model, month, temp_anom_f / 1.8, rainy, cloud - normal_cloud, moon)
base = predict(model, month, 0.0, False, 0.0, 0.5)
change = np.exp(pred - base) - 1

st.divider()
st.metric("Expected moth activity vs. baseline day", f"{change:+.0%}")
st.caption("Baseline: a dry day with normal temperature and cloud cover and a half moon, "
           "in the same month.")

if change >= 0.25:
    st.success("Good moth night. Set up a light and a white sheet.")
elif change >= -0.10:
    st.info("About average.")
else:
    st.warning("Below average. Cold, wet, or bright-moon conditions are working against you.")

if month in [10, 11, 12, 1, 2, 3, 4]:
    st.write("Warmth matters most in the cool months. In this model, each °C above "
             "normal is worth roughly +6% moth share.")
else:
    st.write("In the warm months, temperature has almost no effect in this model, "
             "so rain and clouds are the main weather factors.")

st.caption("Based on iNaturalist moth sightings in DFW, 2020-2025. This is a statistical "
           "estimate of how sightings compare with a baseline day, not a guarantee, "
           "and sightings reflect observer behavior as well as moth activity.")