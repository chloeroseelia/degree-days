import json
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import streamlit as st
import streamlit.components.v1 as components

HERE = Path(__file__).parent
DATA = HERE / "moths" / "moths_with_weather.csv"
SPECIES_CSV = HERE / "moths" / "species_monthly_full.csv"
FAMILY_CSV = HERE / "moths" / "species_families.csv"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
COOL = [10, 11, 12, 1, 2, 3, 4]
SHIFT_PER_C = 0.15  # assumption: months of seasonal shift per degree C, cool months only

# The lights engine. Two canvases: one behind the panels and cards, one in front.
FIREFLY_JS = r'''
(function(){
 if(window.__ff2Started) return; window.__ff2Started = true;
 const D = document;
 const old = D.getElementById('ff-canvas'); if(old) old.remove();
 const app = D.querySelector('.stApp') || D.body;
 function mk(id, z){
  let c = D.getElementById(id);
  if(!c){
   c = D.createElement('canvas'); c.id = id;
   c.style.cssText = 'position:fixed;left:0;top:0;width:100vw;height:100vh;pointer-events:none;z-index:' + z + ';';
   app.appendChild(c);
  }
  return c;
 }
 const cvB = mk('ff-back', 0), cvF = mk('ff-front', 5);
 const cB = cvB.getContext('2d'), cF = cvF.getContext('2d');
 let W = 0, H = 0;
 function resize(){
  const d = window.devicePixelRatio || 1;
  W = window.innerWidth; H = window.innerHeight;
  [[cvB, cB], [cvF, cF]].forEach(function(p){
   p[0].width = W*d; p[0].height = H*d; p[1].setTransform(d,0,0,d,0,0);
  });
 }
 resize(); window.addEventListener('resize', resize);
 function cfg(){ return window.__ffcfg || {n:20, b:0.8}; }
 const PAL = [[255,246,214],[255,214,140],[255,184,102],[245,170,140],[255,230,170]];
 const MAX = 100, parts = [];
 for(let i=0;i<MAX;i++){
  const front = Math.random() < 0.4;
  parts.push({x:Math.random()*W, y:Math.random()*H, ang:Math.random()*6.283,
   spd:6+Math.random()*9, front:front,
   size: front ? 2.2+Math.random()*2.4 : 1.3+Math.random()*1.6,
   dim: front ? 1 : 0.75,
   col: PAL[Math.floor(Math.random()*PAL.length)],
   pulse:0.35+Math.random()*0.6, phase:Math.random()*6.283,
   vis:0, ovx:0, ovy:0, g:false, orb:0, boost:0});
 }
 const mouse = {x:-9999, y:-9999};
 D.addEventListener('mousemove', e => { mouse.x = e.clientX; mouse.y = e.clientY; });
 D.documentElement.addEventListener('mouseleave', () => { mouse.x = -9999; mouse.y = -9999; });
 let hov = null;
 function release(){ parts.forEach(p => p.g = false); hov = null; }
 function gather(el){
  const r = el.getBoundingClientRect();
  const cx = r.left + r.width/2, cy = r.top + r.height/2;
  const n = Math.max(Math.round(cfg().n), 1);
  parts.slice(0, n)
   .map(p => ({p:p, d:(p.x-cx)*(p.x-cx)+(p.y-cy)*(p.y-cy)}))
   .sort((a,b) => a.d - b.d).slice(0, 7)
   .forEach((o,i) => { o.p.g = true; o.p.orb = i/7*6.283; });
 }
 D.addEventListener('mouseover', e => {
  const c = e.target.closest ? e.target.closest('.moth-card') : null;
  if(c !== hov){ release(); if(c){ hov = c; gather(c); } }
 });
 let last = performance.now();
 function frame(now){
  const dt = Math.min((now-last)/1000, 0.05); last = now;
  const t = now/1000, c = cfg(), n = c.n;
  if(hov && !hov.isConnected) release();
  let cx = 0, cy = 0, rw = 0, rh = 0;
  if(hov){
   const r = hov.getBoundingClientRect();
   cx = r.left + r.width/2; cy = r.top + r.height/2;
   rw = r.width/2 + 16; rh = r.height/2 + 16;
  }
  cB.clearRect(0, 0, W, H); cF.clearRect(0, 0, W, H);
  for(let i=0;i<MAX;i++){
   const p = parts[i], want = i < n ? 1 : 0;
   p.vis += (want - p.vis) * Math.min(dt*1.5, 1);
   if(p.vis < 0.01 && !want) continue;
   p.ang += (Math.random()-0.5) * 1.2 * dt;
   p.x += Math.cos(p.ang)*p.spd*dt + p.ovx*dt;
   p.y += Math.sin(p.ang)*p.spd*dt + p.ovy*dt;
   if(p.g && hov){
    const a = p.orb + t*0.5;
    const tx = cx + Math.cos(a)*rw, ty = cy + Math.sin(a)*rh;
    p.ovx += (tx-p.x)*3*dt; p.ovy += (ty-p.y)*3*dt;
    p.boost += (1-p.boost)*dt*3;
   } else {
    p.boost += (0-p.boost)*dt*2;
    const dx = p.x-mouse.x, dy = p.y-mouse.y, d = Math.hypot(dx, dy);
    if(d < 150 && d > 0.1){
     const f = (1-d/150)*320;
     p.ovx += dx/d*f*dt; p.ovy += dy/d*f*dt;
    }
   }
   const damp = Math.exp(-(p.g ? 3.5 : 1.6)*dt);
   p.ovx *= damp; p.ovy *= damp;
   if(p.x < -30) p.x = W+30; if(p.x > W+30) p.x = -30;
   if(p.y < -30) p.y = H+30; if(p.y > H+30) p.y = -30;
   const pulse = 0.5 + 0.5*Math.sin(t*p.pulse*2 + p.phase);
   let a = c.b * p.vis * p.dim * (0.12 + 0.78*pulse);
   a = Math.min(a * (1 + 0.7*p.boost), 1);
   const r = p.size * (5 + 3*p.boost);
   const col = p.col, rgb = col[0] + ',' + col[1] + ',' + col[2];
   const ctx = (p.front || p.g) ? cF : cB;
   const g = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, r);
   g.addColorStop(0, 'rgba(255,248,226,' + a + ')');
   g.addColorStop(0.3, 'rgba(' + rgb + ',' + (a*0.5) + ')');
   g.addColorStop(1, 'rgba(' + rgb + ',0)');
   ctx.fillStyle = g;
   ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, 6.283); ctx.fill();
  }
  requestAnimationFrame(frame);
 }
 requestAnimationFrame(frame);
})();
'''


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


def fireflies(change):
    """More and brighter lights on good nights. Drawn by a script in the page."""
    n = int(np.clip(round(16 + 36 * change), 4, 90))
    brightness = float(np.clip(0.55 + change, 0.35, 1.0))
    html = (
        "<script>"
        "const P = window.parent;"
        f"P.__ffcfg = {{n: {n}, b: {brightness:.2f}}};"
        "if (!P.__ff2Started) {"
        "  const s = P.document.createElement('script');"
        f"  s.textContent = {json.dumps(FIREFLY_JS)};"
        "  P.document.head.appendChild(s);"
        "}"
        "</script>"
    )
    components.html(html, height=0)


def moon_html(moon):
    return f'<div class="moon-halo" style="opacity:{0.05 + 0.35 * moon:.2f}"></div>'


def card_html(nm, sci, fam, frac, tag, row, month):
    mx = row.max() or 1
    bars = "".join(
        f'<div class="bar{" now" if m == month else ""}" '
        f'style="height:{3 + 22 * row[m] / mx:.0f}px"></div>'
        for m in range(1, 13))
    ini = "".join(f"<span>{c}</span>" for c in "JFMAMJJASOND")
    return (
        f'<div class="moth-card t-{tag.replace(" ", "-")}"><div class="moth-name">{nm}</div>'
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
        radial-gradient(ellipse at 20% 0%, rgba(150,110,140,0.20), transparent 55%),
        radial-gradient(ellipse at 90% 80%, rgba(200,140,90,0.14), transparent 50%),
        #0d1330;
}
/* let the page content sit above the back layer of fireflies */
[data-testid="stAppViewContainer"] {background: transparent;}
[data-testid="stMain"] {position: relative; z-index: 2; background: transparent;}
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
    margin: 1rem 0 0.5rem 0; border: 1px solid rgba(232,190,130,0.22);
}
.result-number {font-family: 'Cormorant Garamond', Georgia, serif;
                font-size: 4.2rem; font-weight: 600; line-height: 1.1;}
.result-label {font-size: 1rem; opacity: 0.85; margin-top: 0.4rem; letter-spacing: 1px;}

/* species cards: muted and flat */
.moth-card {
    position: relative;
    border-radius: 16px; padding: 1rem 0.9rem; margin-bottom: 0.8rem; min-height: 11.5rem;
    background: linear-gradient(180deg, rgba(24,31,72,0.78), rgba(18,24,58,0.78));
    border: 1px solid rgba(216,201,163,0.10);
    transition: border-color 0.4s, box-shadow 0.4s;
}
.moth-card::before {
    content: ""; position: absolute; left: 14px; right: 14px; top: 0; height: 2px;
    border-radius: 0 0 2px 2px; background: var(--accent, #e2cda0); opacity: 0.35;
}
.moth-card:hover {
    border-color: rgba(232,190,130,0.34);
    box-shadow: 0 0 22px rgba(232,170,110,0.14);
}
.t-peaking {--accent: #eab56e;}
.t-building {--accent: #8f93f2;}
.t-fading {--accent: #b0907f;}
.t-in-flight {--accent: #7f9bb8;}
.moth-name {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.25rem;
            font-weight: 600; line-height: 1.15; color: #e8dec6;}
.moth-sci {font-size: 0.75rem; font-style: italic; opacity: 0.55; margin-top: 0.15rem;}
.moth-bar {height: 6px; border-radius: 3px; background: rgba(255,255,255,0.07);
           margin: 0.7rem 0 0.4rem 0; overflow: hidden;}
.moth-fill {height: 100%; border-radius: 3px;
            background: linear-gradient(90deg, #6f74c4, #d4b080);}
.moth-tag {font-size: 0.72rem; letter-spacing: 1px; text-transform: uppercase;
           color: #d2bf98; opacity: 0.8;}
.strip {display: flex; align-items: flex-end; gap: 2px; height: 26px; margin-top: 0.7rem;}
.bar {flex: 1; background: rgba(143,147,242,0.35); border-radius: 1px;}
.bar.now {background: #e2c58f;}
.ini {display: flex; gap: 2px; font-size: 0.55rem; opacity: 0.45; margin-top: 2px;}
.ini span {flex: 1; text-align: center;}

/* the two big panels (inputs and graph): solid slabs, lighter than the page,
   with a soft firefly-gold glow */
[data-testid="stVerticalBlockBorderWrapper"],
.st-key-inputs, .st-key-graph {
    position: relative;
    background: linear-gradient(180deg, #263855 0%, #1b2b42 100%) !important;
    border: 1px solid rgba(255,214,140,0.38) !important;
    border-radius: 20px;
    padding: 0.7rem 0.9rem;
    box-shadow:
        0 0 0 5px rgba(255,214,140,0.05),
        0 0 22px 2px rgba(255,214,140,0.10),
        0 0 56px 12px rgba(255,196,110,0.05),
        0 22px 40px rgba(3,6,20,0.70),
        inset 0 1px 0 rgba(255,236,190,0.12),
        inset 0 0 40px rgba(255,214,140,0.02);
}
[data-testid="stVerticalBlockBorderWrapper"]::before,
.st-key-inputs::before, .st-key-graph::before {
    content: ""; position: absolute; left: 22px; right: 22px; top: 0; height: 2px;
    border-radius: 0 0 2px 2px;
    background: linear-gradient(90deg, rgba(255,214,140,0), rgba(255,214,140,0.65), rgba(255,214,140,0));
}

/* moon halo */
.moon-halo {
    position: fixed; top: -90px; right: -90px; width: 340px; height: 340px;
    border-radius: 50%; pointer-events: none; z-index: 0;
    background: radial-gradient(circle, rgba(244,232,206,0.9) 0%, rgba(244,232,206,0) 68%);
}
</style>
""", unsafe_allow_html=True)

st.title("Moth Night Forecast")
st.markdown('<div class="subtitle">How good will moth-watching be in Dallas-Fort Worth? '
            'Enter a forecast and compare it with a typical day.</div>',
            unsafe_allow_html=True)

model, normals = load_model()
piv, meta = load_species()

with st.container(border=True, key="inputs"):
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

st.markdown(moon_html(moon), unsafe_allow_html=True)
fireflies(change)

if change >= 0.25:
    bg = "radial-gradient(circle at 50% 40%, #35496b 0%, #1b2b42 78%)"
    glow = "0 0 44px rgba(255,214,140,0.20), 0 0 0 1px rgba(255,214,140,0.30)"
    emoji, verdict = "✦", "Better than a typical day this month"
elif change >= -0.10:
    bg = "radial-gradient(circle at 50% 40%, #2d4060 0%, #1b2b42 78%)"
    glow = "0 0 26px rgba(143,160,214,0.14), 0 0 0 1px rgba(255,214,140,0.16)"
    emoji, verdict = "✧", "About a typical day for this month"
else:
    bg = "radial-gradient(circle at 50% 40%, #27364f 0%, #1a2a40 78%)"
    glow = "0 0 12px rgba(140,150,170,0.10), 0 0 0 1px rgba(255,214,140,0.08)"
    emoji, verdict = "·", "Below a typical day this month"

st.markdown(
    f'<div class="result-card" style="background:{bg}; box-shadow:{glow}; color:#f2e8d0;">'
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
           "moth's year: the bright one is the current month. Hover a card and the lights "
           "gather. Not a count of how many moths there are.")
cards = likely_out(piv, meta, month, shift)
for start in (0, 4):
    cols = st.columns(4)
    for col, (nm, sci, fam, frac, tag) in zip(cols, cards[start:start + 4]):
        with col:
            st.markdown(card_html(nm, sci, fam, frac, tag, piv.loc[sci], month),
                        unsafe_allow_html=True)

chart_box = st.container(border=True, key="graph")
chart_box.subheader(f"How temperature changes things in {month_name}")
lo = max(-5, min(int(round(normal_f)) - 25, int(temp_f) - 5))
hi = min(112, max(int(round(normal_f)) + 25, int(temp_f) + 5))
xs = np.arange(lo, hi + 1)
ys = [np.exp(predict(model, month, (x - normal_f) / 1.8, rainy, cloud_anom, moon) - base) - 1
      for x in xs]
curve = pd.DataFrame({"temp": xs, "change": ys, "zero": 0.0})
here = pd.DataFrame({"temp": [temp_f], "change": [change], "label": [f"{change:+.0%}"]})

IVORY, PERI, MUTED = "#ffd68c", "#8f93f2", "#9a9288"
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
    labelColor="#e6d3a8", titleColor="#e6d3a8", titleFontWeight="normal",
    gridColor="rgba(255,214,140,0.10)", domainColor="rgba(255,214,140,0.30)",
    tickColor="rgba(255,214,140,0.30)")
chart_box.altair_chart(chart, theme=None)
chart_box.caption("The glowing dot is your current forecast. The dotted horizontal line is a "
                  "typical day, and the faint vertical line is this month's normal temperature. "
                  "Rain, cloud cover and moon are held at your settings.")

if month in COOL:
    chart_box.write("In the cool months, warm spells wake moths up: each 10°F above normal "
                    "is worth roughly +40%.")
else:
    chart_box.write("In the warm months, temperature barely matters. Rain and clouds are "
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
        "brighter lights mean a better forecast, some drift behind the panels and some "
        "in front, they move away from your cursor, and a few gather around a card when "
        "you hover it. Sightings reflect observer behavior as well as moth activity, so "
        "treat everything here as a statistical estimate, not a guarantee.")
    st.markdown("[View the code and write-up on GitHub](https://github.com/chloeroseelia/degree-days)")