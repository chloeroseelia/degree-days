from pathlib import Path

import altair as alt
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
MAX_LIGHTS = 56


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


def lights_html(change, moon):
    """Drifting lights: more and brighter on good nights, fewer and dimmer on bad ones."""
    n = int(np.clip(round(16 + 28 * change), 4, MAX_LIGHTS))
    brightness = float(np.clip(0.55 + change, 0.35, 1.0))
    rng = np.random.default_rng(7)  # fixed seed so positions stay stable as n changes
    parts = []
    for i in range(MAX_LIGHTS):
        x, y = rng.uniform(2, 98), rng.uniform(5, 95)
        size = rng.uniform(3, 7)
        dur, pulse = rng.uniform(9, 18), rng.uniform(3, 6)
        delay = -rng.uniform(0, dur)
        dx, dy = rng.uniform(-70, 70), rng.uniform(-70, 70)
        if i < n:
            parts.append(
                f'<div class="firefly" style="left:{x:.1f}vw;top:{y:.1f}vh;'
                f'width:{size:.1f}px;height:{size:.1f}px;'
                f'animation-duration:{dur:.1f}s,{pulse:.1f}s;'
                f'animation-delay:{delay:.1f}s,{delay:.1f}s;'
                f'--dx:{dx:.0f}px;--dy:{dy:.0f}px"></div>')
    halo = f'<div class="moon-halo" style="opacity:{0.05 + 0.35 * moon:.2f}"></div>'
    return f'{halo}<div style="opacity:{brightness:.2f}">{"".join(parts)}</div>'


def card_html(nm, sci, fam, frac, tag, row, month):
    mx = row.max() or 1
    bars = "".join(
        f'<div class="bar{" now" if m == month else ""}" '
        f'style="height:{3 + 22 * row[m] / mx:.0f}px"></div>'
        for m in range(1, 13))
    ini = "".join(f"<span>{c}</span>" for c in "JFMAMJJASOND")
    return (
        f'<div class="moth-card"><div class="moth-name">{nm}</div>'
        f'<div class="moth-sci">{sci} · {fam}</div>'
        f'<div class="moth-bar"><div class="moth-fill" style="width:{frac * 100:.0f}%"></div></div>'
        f'<div class="moth-tag">{tag}</div>'
        f'<div class="strip">{bars}</div><div class="ini">{ini}</div></div>')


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

/* species cards */
.moth-card {
    border-radius: 16px; padding: 1rem 0.9rem; margin-bottom: 0.8rem; min-height: 11rem;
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
.strip {display: flex; align-items: flex-end; gap: 2px; height: 26px; margin-top: 0.7rem;}
.bar {flex: 1; background: rgba(143,147,242,0.45); border-radius: 1px;}
.bar.now {background: #e2cda0;}
.ini {display: flex; gap: 2px; font-size: 0.55rem; opacity: 0.5; margin-top: 2px;}
.ini span {flex: 1; text-align: center;}

/* drifting lights and moon halo */
.firefly {
    position: fixed; border-radius: 50%; background: #f3e7b8; pointer-events: none;
    z-index: 0; opacity: 0;
    box-shadow: 0 0 10px 3px rgba(243,231,184,0.55), 0 0 24px 8px rgba(226,205,160,0.25);
    animation-name: drift, blink; animation-timing-function: ease-in-out;
    animation-iteration-count: infinite; animation-direction: alternate, alternate;
}
@keyframes drift {from {transform: translate(0, 0);} to {transform: translate(var(--dx), var(--dy));}}
@keyframes blink {0% {opacity: 0.1;} 50% {opacity: 0.9;} 100% {opacity: 0.15;}}
.moon-halo {
    position: fixed; top: -90px; right: -90px; width: 340px; height: 340px;
    border-radius: 50%; pointer-events: none; z-index: 0;
    background: radial-gradient(circle, rgba(239,230,207,0.9) 0%, rgba(239,230,207,0) 68%);
}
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

st.markdown(lights_html(change, moon), unsafe_allow_html=True)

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
st.caption("Most often photographed in this month, 2020-2025. The small bars show each "
           "moth's year: the bright one is the current month. Not a count of how many moths there are.")
cards = likely_out(piv, meta, month, shift)
for start in (0, 4):
    cols = st.columns(4)
    for col, (nm, sci, fam, frac, tag) in zip(cols, cards[start:start + 4]):
        with col:
            st.markdown(card_html(nm, sci, fam, frac, tag, piv.loc[sci], month),
                        unsafe_allow_html=True)

st.subheader(f"How temperature changes things in {month_name}")
lo = max(-5, min(int(round(normal_f)) - 25, int(temp_f) - 5))
hi = min(112, max(int(round(normal_f)) + 25, int(temp_f) + 5))
xs = np.arange(lo, hi + 1)
ys = [np.exp(predict(model, month, (x - normal_f) / 1.8, rainy, cloud_anom, moon) - base) - 1
      for x in xs]
curve = pd.DataFrame({"temp": xs, "change": ys, "zero": 0.0})
here = pd.DataFrame({"temp": [temp_f], "change": [change], "label": [f"{change:+.0%}"]})

IVORY, PERI, MUTED = "#e2cda0", "#8f93f2", "#8c9088"
x_enc = alt.X("temp:Q", title="Average daily temperature (°F)",
              scale=alt.Scale(domain=[lo, hi], nice=False))
y_enc = alt.Y("change:Q", title="Moth activity vs. a typical day",
              axis=alt.Axis(format="+.0%"))

area = alt.Chart(curve).mark_area(color=PERI, opacity=0.18).encode(
    x=x_enc, y=y_enc, y2="zero:Q")
line = alt.Chart(curve).mark_line(color=IVORY, strokeWidth=2.5).encode(x=x_enc, y=y_enc)
hover = alt.Chart(curve).mark_circle(opacity=0, size=90).encode(
    x=x_enc, y=y_enc,
    tooltip=[alt.Tooltip("temp:Q", title="Temp (°F)"),
             alt.Tooltip("change:Q", title="vs. typical day", format="+.0%")])
zero_rule = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(
    strokeDash=[4, 4], color=MUTED, opacity=0.7).encode(y="y:Q")
normal_rule = alt.Chart(pd.DataFrame({"x": [normal_f]})).mark_rule(
    strokeDash=[2, 4], color=MUTED, opacity=0.5).encode(x="x:Q")
halo = alt.Chart(here).mark_circle(color=IVORY, opacity=0.25, size=700).encode(
    x="temp:Q", y="change:Q")
dot = alt.Chart(here).mark_circle(color=IVORY, size=140).encode(x="temp:Q", y="change:Q")
tag = alt.Chart(here).mark_text(
    dy=-24, color=IVORY, fontSize=15, fontWeight="bold").encode(
    x="temp:Q", y="change:Q", text="label:N")

chart = (area + zero_rule + normal_rule + line + hover + halo + dot + tag).properties(
    height=320, width="container"
).configure(background="rgba(0,0,0,0)").configure_view(stroke=None).configure_axis(
    labelColor="#d8c9a3", titleColor="#d8c9a3", titleFontWeight="normal",
    gridColor="rgba(216,201,163,0.08)", domainColor="rgba(216,201,163,0.25)",
    tickColor="rgba(216,201,163,0.25)")
st.altair_chart(chart, theme=None)
st.caption("The glowing dot is your current forecast. The dotted horizontal line is a "
           "typical day, and the faint vertical line is this month's normal temperature. "
           "Rain, cloud cover and moon are held at your settings.")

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
        "fitted value. The drifting lights and moon glow are decoration: more and "
        "brighter lights mean a better forecast. Sightings reflect observer behavior "
        "as well as moth activity, so treat everything here as a statistical "
        "estimate, not a guarantee.")
    st.markdown("[View the code and write-up on GitHub](https://github.com/chloeroseelia/degree-days)")