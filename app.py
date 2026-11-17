from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import streamlit as st

HERE = Path(__file__).parent
DATA = HERE / "moths" / "moths_with_weather.csv"
SPECIES_CSV = HERE / "moths" / "species_monthly_full.csv"
FAMILY_CSV = HERE / "moths" / "species_families.csv"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
COOL = [10, 11, 12, 1, 2, 3, 4]
SHIFT_PER_C = 0.15  # assumption: months of seasonal shift per degree C, cool months only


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


@st.cache_data
def load_species():
    d = pd.read_csv(SPECIES_CSV)
    f = pd.read_csv(FAMILY_CSV)
    d = d.merge(f, on="species", how="left")
    d["name"] = d["common_name"].fillna(d["species"])
    piv = d.pivot_table(index="species", columns="month",
                        values="count", aggfunc="sum").fillna(0)
    meta = d.drop_duplicates("species").set_index("species")[["name", "family"]]
    return piv, meta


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


def likely_out(piv, meta, month, shift, n=8):
    pos = (month - 1) + shift
    lo = int(np.floor(pos))
    frac = pos - lo
    a = piv[(lo % 12) + 1]
    b = piv[((lo + 1) % 12) + 1]
    score = (a * (1 - frac) + b * frac).sort_values(ascending=False).head(n)
    out = []
    for sp, s in score.items():
        row = piv.loc[sp]
        cur, nxt, prv = row[month], row[month % 12 + 1], row[(month - 2) % 12 + 1]
        if cur >= 0.8 * row.max():
            tag = "peaking"
        elif nxt > cur * 1.3:
            tag = "building"
        elif prv > cur * 1.3:
            tag = "fading"
        else:
            tag = "in flight"
        out.append((meta.loc[sp, "name"], sp, meta.loc[sp, "family"], s, tag))
    top = max(o[3] for o in out) or 1
    return [(nm, sci, fam, s / top, tag) for nm, sci, fam, s, tag in out]


st.set_page_config(page_title="Moth Night Forecast", page_icon="✦")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;600&display=swap');

.stApp {
    background:
        radial-gradient(ellipse at 20% 0%, rgba(120,100,140,0.18), transparent 55%),
        radial-gradient(ellipse at 90% 80%, rgba(180,140,100,0.08), transparent 50%),
        #0d1330;
}
/* paper grain, drawn in code so no image file is needed */
.stApp::before {
    content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 0;
    opacity: 0.35; mix-blend-mode: soft-light;
    background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='220' height='220'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.8' numOctaves='3' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");
}
h1, h2, h3 {font-family: 'Cormorant Garamond', Georgia, serif !important;
            font-weight: 600 !important; letter-spacing: 0.5px;}
h1 {text-align: center; font-size: 3rem !important;}
.subtitle {text-align: center; opacity: 0.7; margin-bottom: 1.5rem; font-style: italic;}
.result-card {
    border-radius: 22px; padding: 2rem 1rem; text-align: center;
    margin: 1rem 0 0.5rem 0; border: 1px solid rgba(216,201,163,0.18);
}
.result-number {font-family: 'Cormorant Garamond', Georgia, serif;
                font-size: 4.2rem; font-weight: 600; line-height: 1.1;}
.result-label {font-size: 1rem; opacity: 0.85; margin-top: 0.4rem; letter-spacing: 1px;}
.moth-card {
    border-radius: 16px; padding: 1rem 0.9rem; margin-bottom: 0.8rem; min-height: 8.5rem;
    background: radial-gradient(circle at 50% 0%, #1d2658 0%, #141c3d 80%);
    border: 1px solid rgba(216,201,163,0.14);
}
.moth-name {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.25rem;
            font-weight: 600; line-height: 1.15; color: #efe6cf;}
.moth-sci {font-size: 0.75rem; font-style: italic; opacity: 0.6; margin-top: 0.15rem;}
.moth-bar {height: 6px; border-radius: 3px; background: rgba(255,255,255,0.08);
           margin: 0.7rem 0 0.4rem 0; overflow: hidden;}
.moth-fill {height: 100%; border-radius: 3px;
            background: linear-gradient(90deg, #8f93f2, #e2cda0);}
.moth-tag {font-size: 0.72rem; letter-spacing: 1px; text-transform: uppercase;
           color: #d8c9a3; opacity: 0.9;}
</style>
""", unsafe_allow_html=True)

st.title("Moth Night Forecast")
st.markdown('<div class="subtitle">How good will moth-watching be in Dallas-Fort Worth? '
            'Enter a forecast and compare it with a typical day.</div>',
            unsafe_allow_html=True)

model, normals = load_model()
piv, meta = load_species()

with st.container(border=True):
    col1, col2 = st.columns(2)
    with col1:
        month_name = st.selectbox("Month", MONTHS, index=pd.Timestamp.today().month - 1)
        month = MONTHS.index(month_name) + 1
        normal_f = normals.loc[month, "temperature_2m_mean"] * 9 / 5 + 32
        temp_f = st.slider(
            f"Average daily temperature (°F). Normal for {month_name} is about {normal_f:.0f}°F",
            -5, 112, int(round(normal_f)), key=f"temp_{month}")
        rainy = st.checkbox("Rain expected (1 mm or more)")
    with col2:
        normal_cloud = normals.loc[month, "cloud_cover_mean"]
        cloud = st.slider(
            f"Cloud cover (%). Normal is about {normal_cloud:.0f}%",
            0, 100, int(round(normal_cloud)), key=f"cloud_{month}")
        moon_pct = st.slider("Moon illumination (%)  (0 = new moon, 100 = full moon)",
                             0, 100, 50, 5)

moon = moon_pct / 100
temp_anom_c = (temp_f - normal_f) / 1.8
cloud_anom = cloud - normal_cloud
base = predict(model, month, 0.0, False, 0.0, 0.5)
pred = predict(model, month, temp_anom_c, rainy, cloud_anom, moon)
change = np.exp(pred - base) - 1

if change >= 0.25:
    bg = "radial-gradient(circle at 50% 40%, #3b4a82 0%, #141c3d 75%)"
    glow = "0 0 60px rgba(226,205,160,0.35)"
    emoji, verdict = "✦", "Better than a typical day this month"
elif change >= -0.10:
    bg = "radial-gradient(circle at 50% 40%, #2b3270 0%, #141c3d 75%)"
    glow = "0 0 35px rgba(143,147,242,0.25)"
    emoji, verdict = "✧", "About a typical day for this month"
else:
    bg = "radial-gradient(circle at 50% 40%, #232a3a 0%, #121828 75%)"
    glow = "0 0 15px rgba(140,144,136,0.15)"
    emoji, verdict = "·", "Below a typical day this month"

st.markdown(
    f'<div class="result-card" style="background:{bg}; box-shadow:{glow}; color:#efe6cf;">'
    f'<div class="result-number">{emoji} {change:+.0%}</div>'
    f'<div class="result-label">{verdict}</div></div>',
    unsafe_allow_html=True)
st.caption("Compared with a dry day in the same month with normal temperature and "
           "cloud cover and a half moon.")

if change >= 0.25:
    st.info("Worth setting up a light and a white sheet tonight.")

# Likely out tonight
shift = float(np.clip(SHIFT_PER_C * temp_anom_c, -1, 1)) if month in COOL else 0.0
st.subheader("Likely out tonight")
st.caption("Most often photographed in this month, 2020-2025. "
           "Not a count of how many moths there are.")
cards = likely_out(piv, meta, month, shift)
for start in (0, 4):
    cols = st.columns(4)
    for col, (nm, sci, fam, frac, tag) in zip(cols, cards[start:start + 4]):
        with col:
            st.markdown(
                f'<div class="moth-card"><div class="moth-name">{nm}</div>'
                f'<div class="moth-sci">{sci} · {fam}</div>'
                f'<div class="moth-bar"><div class="moth-fill" style="width:{frac*100:.0f}%"></div></div>'
                f'<div class="moth-tag">{tag}</div></div>',
                unsafe_allow_html=True)

st.subheader(f"How temperature changes things in {month_name}")
lo = max(-5, int(round(normal_f)) - 25)
hi = min(112, int(round(normal_f)) + 25)
xs = np.arange(lo, hi + 1)
ys = [(np.exp(predict(model, month, (x - normal_f) / 1.8, rainy, cloud_anom, moon) - base) - 1) * 100
      for x in xs]
chart = pd.DataFrame({"Average daily temperature (°F)": xs,
                      "Change vs. typical day (%)": ys}).set_index("Average daily temperature (°F)")
st.line_chart(chart)

if month in COOL:
    st.write("In the cool months, warm spells wake moths up: each 10°F above normal "
             "is worth roughly +40%.")
else:
    st.write("In the warm months, temperature barely matters. Rain and clouds are "
             "the main weather factors.")

with st.expander("How does this work?"):
    st.write(
        "The forecast card comes from a regression model trained on iNaturalist moth "
        "sightings in the Dallas-Fort Worth area from 2020 to 2025, matched with daily "
        "weather from Open-Meteo. It predicts each day's share of all iNaturalist "
        "observations that were moths, after removing City Nature Challenge and "
        "National Moth Week days. Temperature is the daily average, not the high.")
    st.write(
        "The species cards rank the 80 most-photographed moths by how often each was "
        "photographed in the chosen month. In the cool months, a warm spell shifts the "
        "ranking toward the following month's moths and a cold snap shifts it back. "
        "The size of that shift (about 4 to 5 days per °C) is an assumption, not a "
        "fitted value. Sightings reflect observer behavior as well as moth activity, "
        "so treat everything here as a statistical estimate, not a guarantee.")
    st.markdown("[View the code and write-up on GitHub](https://github.com/chloeroseelia/degree-days)")