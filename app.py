import calendar
import json
from datetime import date, timedelta
from html import escape
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import requests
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
SYNODIC = 29.530588853
INAT = "https://api.inaturalist.org/v1"
OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
WHEN = ["Tonight", "Tomorrow", "This weekend", "Pick a date"]

# Friendly names for moth families
FAMILY_NAMES = {
    "Sphingidae": "Hawk moths",
    "Saturniidae": "Giant silk moths",
    "Erebidae": "Tiger, tussock and underwing moths",
    "Noctuidae": "Owlet moths",
    "Geometridae": "Geometers (inchworm moths)",
    "Crambidae": "Grass moths",
    "Pyralidae": "Snout moths",
    "Tortricidae": "Leafroller moths",
    "Notodontidae": "Prominents",
    "Lasiocampidae": "Tent caterpillar moths",
    "Megalopygidae": "Flannel moths",
    "Limacodidae": "Slug moths",
    "Psychidae": "Bagworm moths",
    "Gelechiidae": "Twirler moths",
    "Tineidae": "Fungus and clothes moths",
    "Plutellidae": "Diamondback moths",
    "Attevidae": "Ailanthus webworm moths",
    "Thyrididae": "Window-winged moths",
}

# Photo licenses we are willing to show (always with credit). Edit this list to be stricter.
LICENSES = {
    "cc0": ("CC0", "https://creativecommons.org/publicdomain/zero/1.0/"),
    "cc-by": ("CC BY", "https://creativecommons.org/licenses/by/4.0/"),
    "cc-by-sa": ("CC BY-SA", "https://creativecommons.org/licenses/by-sa/4.0/"),
    "cc-by-nc": ("CC BY-NC", "https://creativecommons.org/licenses/by-nc/4.0/"),
    "cc-by-nc-sa": ("CC BY-NC-SA", "https://creativecommons.org/licenses/by-nc-sa/4.0/"),
    "cc-by-nd": ("CC BY-ND", "https://creativecommons.org/licenses/by-nd/4.0/"),
    "cc-by-nc-nd": ("CC BY-NC-ND", "https://creativecommons.org/licenses/by-nc-nd/4.0/"),
}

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

# Runs in the browser. It opens and closes the "Pick a date" box the moment a chip is
# clicked, so the slow motion never has to wait for the page to finish re-running.
DREAMY_JS = r'''
(function(){
 if(window.__ddStarted) return; window.__ddStarted = true;
 const D = document;
 let want, wantAt = 0;
 function serverOpen(){ return !!D.querySelector('.dd-state.on'); }
 function apply(open){
  const el = D.querySelector('.st-key-pickreveal');
  if(el) el.classList.toggle('dd-open', open);
 }
 D.addEventListener('click', function(e){
  const b = e.target.closest ? e.target.closest('button') : null;
  if(!b) return;
  const t = (b.textContent || '').trim();
  if(t === 'Pick a date'){ want = true; wantAt = Date.now(); apply(true); }
  else if(t === 'Tonight' || t === 'Tomorrow' || t === 'This weekend'){
   want = false; wantAt = Date.now(); apply(false);
  }
 }, true);
 setInterval(function(){
  const now = serverOpen();
  if(want !== undefined && (want === now || Date.now() - wantAt > 4000)) want = undefined;
  apply(want !== undefined ? want : now);
 }, 250);
})();
'''


# ---------------------------------------------------------------- data and model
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


@st.cache_data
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


# ---------------------------------------------------------------- moon
def moon_phase(d):
    """0 = new moon, 0.5 = full moon, for the evening of date d."""
    t = pd.Timestamp(d) + pd.Timedelta(hours=21)
    days = (t - pd.Timestamp("2000-01-06 18:14")).total_seconds() / 86400
    return (days % SYNODIC) / SYNODIC


def moon_illum(phase):
    return float((1 - np.cos(2 * np.pi * phase)) / 2)


def phase_name(p):
    if p < 0.03 or p > 0.97:
        return "New moon"
    if p < 0.22:
        return "Waxing crescent"
    if p < 0.28:
        return "First quarter"
    if p < 0.47:
        return "Waxing gibbous"
    if p < 0.53:
        return "Full moon"
    if p < 0.72:
        return "Waning gibbous"
    if p < 0.78:
        return "Last quarter"
    return "Waning crescent"


def moon_svg(phase, glow, size=46):
    r, cx, cy = 20, 24, 24
    k = moon_illum(phase)
    rx = r * abs(1 - 2 * k)
    sweep = 1 if k > 0.5 else 0
    path = (f"M{cx},{cy - r} A{r},{r} 0 0 1 {cx},{cy + r} "
            f"A{rx:.2f},{r} 0 0 {sweep} {cx},{cy - r} Z")
    flip = "" if phase < 0.5 else ' transform="translate(48,0) scale(-1,1)"'
    px = 4 + 12 * glow
    alpha = 0.25 + 0.6 * glow
    return (
        f'<svg viewBox="0 0 48 48" width="{size}" height="{size}" '
        f'style="filter:drop-shadow(0 0 {px:.0f}px rgba(255,214,140,{alpha:.2f}))">'
        f'<circle cx="24" cy="24" r="20" fill="#1a2240" stroke="rgba(255,214,140,0.22)"/>'
        f'<path d="{path}" fill="#f3e3b8"{flip}/></svg>')


# ---------------------------------------------------------------- forecast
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


def reset_conditions():
    st.session_state["fc_id"] = st.session_state.get("fc_id", 0) + 1


def toggle_more():
    st.session_state["more"] = not st.session_state.get("more", False)


def hold(key):
    """If a pill is clicked off, put the previous choice back so something stays selected."""
    v = st.session_state.get(key)
    if v is None:
        st.session_state[key] = st.session_state.get(key + "_last")
    else:
        st.session_state[key + "_last"] = v


# ---------------------------------------------------------------- species photos
@st.cache_data(ttl=86400, show_spinner=False)
def species_photo(sci):
    """An openly licensed photo from iNaturalist, or a record saying none was found."""
    r = requests.get(f"{INAT}/taxa", params={"q": sci, "rank": "species", "per_page": 5},
                     timeout=20)
    r.raise_for_status()
    match = next((t for t in r.json()["results"] if t["name"] == sci), None)
    if not match:
        return None
    r = requests.get(f"{INAT}/taxa/{match['id']}", timeout=20)
    r.raise_for_status()
    taxon = r.json()["results"][0]
    photos = []
    if taxon.get("default_photo"):
        photos.append(taxon["default_photo"])
    photos += [tp["photo"] for tp in taxon.get("taxon_photos", []) if tp.get("photo")]
    for p in photos:
        code = (p.get("license_code") or "").lower()
        if code in LICENSES and p.get("medium_url"):
            return {"url": p["medium_url"], "attribution": p.get("attribution", ""),
                    "license": code, "id": p.get("id"), "taxon_id": match["id"]}
    return {"url": None, "taxon_id": match["id"]}


# ---------------------------------------------------------------- species ranking
def likely_out(piv, meta, month, shift, names, n):
    sub = piv.loc[piv.index.isin(names)]
    if sub.empty:
        return []
    pos = (month - 1) + shift
    lo = int(np.floor(pos))
    frac = pos - lo
    a = sub[(lo % 12) + 1]
    b = sub[((lo + 1) % 12) + 1]
    score = (a * (1 - frac) + b * frac).sort_values(ascending=False).head(n)
    out = []
    for sp, s in score.items():
        row = piv.loc[sp]
        mx = row.max()
        cur, nxt, prv = row[month], row[month % 12 + 1], row[(month - 2) % 12 + 1]
        if mx == 0:
            tag = "resting"
        elif cur >= 0.8 * mx:
            tag = "peaking"
        elif cur < 0.15 * mx:
            tag = "building" if nxt > cur * 2 else "resting"
        elif nxt > cur * 1.3:
            tag = "building"
        elif prv > cur * 1.3:
            tag = "fading"
        else:
            tag = "in flight"
        out.append((meta.loc[sp, "name"], sp, meta.loc[sp, "group"], tag))
    return out


def fireflies(change):
    """More and brighter lights on good nights, plus the small script that opens and closes
    the date picker. Both are drawn and run by scripts in the page itself."""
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
        "if (!P.__ddStarted) {"
        "  const s2 = P.document.createElement('script');"
        f"  s2.textContent = {json.dumps(DREAMY_JS)};"
        "  P.document.head.appendChild(s2);"
        "}"
        "</script>"
    )
    components.html(html, height=0)


def moon_html(moon):
    return f'<div class="moon-halo" style="opacity:{0.05 + 0.35 * moon:.2f}"></div>'


def card_html(nm, tag, row, month):
    mx = row.max() or 1
    bars = "".join(
        f'<div class="bar{" now" if m == month else ""}" '
        f'style="height:{3 + 22 * row[m] / mx:.0f}px"></div>'
        for m in range(1, 13))
    ini = "".join(f"<span>{c}</span>" for c in "JFMAMJJASOND")
    return (
        f'<div class="moth-card t-{tag.replace(" ", "-")}">'
        f'<div class="moth-name">{escape(nm)}</div>'
        f'<div class="moth-tag">{tag}</div>'
        f'<div class="strip">{bars}</div><div class="ini">{ini}</div></div>')


def nights_html(stats, today):
    tiles = []
    for x in stats:
        glow = float(np.clip(0.2 + 0.6 * x["chg"], 0.05, 1.0))
        d = x["date"]
        label = "Tonight" if d == today else d.strftime("%a")
        info = f"{x['temp_c'] * 9 / 5 + 32:.0f}°F" + (" · rain" if x["rainy"] else "")
        cls = "good" if x["chg"] >= 0.25 else ""
        tiles.append(
            f'<div class="night"><div class="n-day">{label}</div>'
            f'<div class="n-date">{d:%b} {d.day}</div>'
            f'{moon_svg(x["ph"], glow)}<div class="n-pct {cls}">{x["chg"]:+.0%}</div>'
            f'<div class="n-sub">{info}</div></div>')
    return '<div class="nights">' + "".join(tiles) + "</div>"


def date_card_html(sel_date, change, today, is_open):
    glow = float(np.clip(0.2 + 0.6 * change, 0.05, 1.0))
    ph = moon_phase(sel_date)
    svg = moon_svg(ph, glow, 72)
    title = ("Tonight · " if sel_date == today else "") + f"{sel_date:%a %b} {sel_date.day}"
    sub = f"{phase_name(ph)} · {moon_illum(ph):.0%} lit"
    n = int(round(((0.5 - ph) % 1) * SYNODIC))
    if sel_date == today:
        sub2 = "Full moon tonight" if n == 0 else f"Full moon in {n} day{'s' if n != 1 else ''}"
    else:
        fm = sel_date + timedelta(days=n)
        sub2 = f"Next full moon: {fm:%b} {fm.day}" if n else "Full moon"
    # The hidden marker tells the browser script whether the picker should be open.
    marker = f'<span class="dd-state{" on" if is_open else ""}"></span>'
    return (f'<div class="dcard"><div>{svg}</div><div>'
            f'<div class="dc-date">{title}</div><div class="dc-sub">{sub}</div>'
            f'<div class="dc-sub2">{sub2}</div></div>{marker}</div>')


# ---------------------------------------------------------------- details dialog
def year_chart(row, month):
    df = pd.DataFrame({"month": MONTHS, "count": [float(row[m]) for m in range(1, 13)],
                       "now": [m == month for m in range(1, 13)]})
    chart = alt.Chart(df).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
        x=alt.X("month:N", sort=MONTHS, title=None),
        y=alt.Y("count:Q", title="Sightings"),
        color=alt.condition("datum.now", alt.value("#ffd68c"), alt.value("#6f78c4")),
        tooltip=[alt.Tooltip("month:N", title="Month"),
                 alt.Tooltip("count:Q", title="Sightings")],
    ).properties(height=220).configure(background="rgba(0,0,0,0)").configure_view(
        stroke=None).configure_axis(
        labelColor="#e6d3a8", titleColor="#e6d3a8", titleFontWeight="normal",
        gridColor="rgba(255,214,140,0.10)", domainColor="rgba(255,214,140,0.30)",
        tickColor="rgba(255,214,140,0.30)")
    return chart


def open_details(sci, nm, grp, row, month):
    @st.dialog(nm, width="large")
    def _dialog():
        st.caption(f"{sci} · {grp}")
        left, right = st.columns([1, 1])
        with left:
            try:
                ph = species_photo(sci)
            except Exception:
                ph = "error"
            if ph == "error":
                st.caption("Couldn't reach iNaturalist for a photo right now.")
            elif ph is None:
                st.caption("No photo found for this species.")
            elif not ph.get("url"):
                st.caption("No openly licensed photo is available for this species.")
                st.markdown(f"[See it on iNaturalist](https://www.inaturalist.org/taxa/{ph['taxon_id']})")
            else:
                label, link = LICENSES[ph["license"]]
                st.markdown(
                    f'<img src="{escape(ph["url"])}" style="width:100%;border-radius:12px" '
                    f'alt="{escape(nm)}">'
                    f'<div style="font-size:0.78rem;opacity:0.75;margin-top:0.4rem">'
                    f'{escape(ph["attribution"])} · <a href="{link}">{label}</a> · '
                    f'<a href="https://www.inaturalist.org/photos/{ph["id"]}">Photo on iNaturalist</a>'
                    f'</div>', unsafe_allow_html=True)
        with right:
            st.altair_chart(year_chart(row, month), theme=None)
            top = row.sort_values(ascending=False).head(3)
            top = top[top > 0]
            if len(top):
                names = [MONTHS[m - 1] for m in sorted(top.index)]
                joined = ", ".join(names[:-1]) + (" and " if len(names) > 1 else "") + names[-1]
                share = top.sum() / row.sum()
                st.write(f"**Best months:** {joined}, which hold {share:.0%} of its sightings.")
            mx = row.max() or 1
            st.write(f"In {MONTHS[month - 1]} it is at {row[month] / mx:.0%} of its busiest month.")
        st.caption("Counts are research-grade iNaturalist sightings in the Dallas-Fort Worth "
                   "area, 2020-2025, so they reflect what people photograph as well as the moths.")
    _dialog()


# ---------------------------------------------------------------- page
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
[data-testid="stHeader"] {background: transparent;}
.block-container {padding-top: 3.2rem; padding-bottom: 4rem;}
/* keep the page from dimming while it re-runs, so changes feel like one smooth motion */
[data-stale="true"], .stale-element {opacity: 1 !important; transition: none !important;}
/* paper grain, drawn in code so no image file is needed */
.stApp::before {
    content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 0;
    opacity: 0.35; mix-blend-mode: soft-light;
    background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='220' height='220'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.8' numOctaves='3' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");
}
h1, h2, h3 {font-family: 'Cormorant Garamond', Georgia, serif !important;
            font-weight: 600 !important; letter-spacing: 0.5px;}
h1 {text-align: center; font-size: 3rem !important;}
h3 {margin-top: 0.6rem !important;}
.subtitle {text-align: center; opacity: 0.7; margin-bottom: 1.6rem; font-style: italic;}

/* the date card with the big moon */
.dcard {display: flex; gap: 1.2rem; align-items: center; padding: 0.3rem 0.2rem 0.7rem 0.2rem;}
.dc-date {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.75rem;
          font-weight: 600; color: #ffd68c; line-height: 1.1;}
.dc-sub {font-size: 0.88rem; color: #cfcce0; margin-top: 0.2rem;}
.dc-sub2 {font-size: 0.78rem; color: #a9a58f; margin-top: 0.1rem;}
.dd-state {display: none;}

/* pills (the When chips and the month and night choosers) */
[data-testid="stBaseButton-pills"], [data-testid="stBaseButton-pillsActive"] {
    border-radius: 20px !important; font-size: 0.82rem !important;
    padding: 0.15rem 0.85rem !important; min-height: 0 !important;
}
[data-testid="stBaseButton-pills"] {
    background: transparent !important; border: 1px solid rgba(255,214,140,0.30) !important;
    color: #e6d3a8 !important;
}
[data-testid="stBaseButton-pills"]:hover {
    border-color: rgba(255,214,140,0.70) !important; background: rgba(255,214,140,0.08) !important;
    color: #f6dfae !important;
}
[data-testid="stBaseButton-pillsActive"] {
    background: #ffd68c !important; border: 1px solid #ffd68c !important; color: #1e2946 !important;
}

/* "Pick a date": closed by default, eases open when the script adds .dd-open.
   These rules never change, so the slow motion is never interrupted by a re-run. */
.st-key-pickreveal {
    overflow: hidden;
    max-height: 0; opacity: 0; transform: translateY(-14px); filter: blur(5px);
    padding-top: 0; margin-top: -1rem;
    border-top: 1px dashed transparent;
    pointer-events: none; visibility: hidden;
    transition: max-height 1.5s cubic-bezier(0.4, 0, 0.2, 1), opacity 1.2s ease,
                transform 1.5s cubic-bezier(0.4, 0, 0.2, 1), filter 1.2s ease,
                padding-top 1.5s ease, margin-top 1.5s ease,
                border-top-color 1.5s ease, visibility 0s linear 1.5s;
}
.st-key-pickreveal.dd-open {
    max-height: 420px; opacity: 1; transform: translateY(0); filter: blur(0);
    padding-top: 0.8rem; margin-top: 0.5rem;
    border-top-color: rgba(255,214,140,0.28);
    pointer-events: auto; visibility: visible;
    transition: max-height 1.5s cubic-bezier(0.22, 0.61, 0.36, 1), opacity 1.3s ease,
                transform 1.5s cubic-bezier(0.22, 0.61, 0.36, 1), filter 1.3s ease,
                padding-top 1.5s ease, margin-top 1.5s ease,
                border-top-color 1.5s ease, visibility 0s linear 0s;
}
.rv-title {font-size: 0.8rem; color: #a9a58f; margin: 0 0 0.4rem 0; letter-spacing: 0.4px;}

/* the big result card */
.result-card {
    border-radius: 22px; padding: 2rem 1rem; text-align: center; margin: 0.8rem 0 0.4rem 0;
}
.result-number {font-family: 'Cormorant Garamond', Georgia, serif;
                font-size: 4.2rem; font-weight: 600; line-height: 1.1;}
.result-label {font-size: 1rem; opacity: 0.88; margin-top: 0.4rem; letter-spacing: 1px;}
.result-note {font-size: 0.85rem; opacity: 0.7; margin-top: 0.35rem; font-style: italic;}

/* tabs */
.stTabs [data-baseweb="tab-list"] {gap: 1.6rem; border-bottom: 1px solid rgba(255,214,140,0.16);}
.stTabs [data-baseweb="tab"] {
    font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.25rem; font-weight: 600;
    color: #9a9aa8; padding-left: 0.2rem; padding-right: 0.2rem;
}
.stTabs [aria-selected="true"] {color: #ffd68c;}
.stTabs [data-baseweb="tab-highlight"] {background-color: #ffd68c;}

/* species cards: quiet indigo tiles, lighter than the page */
.moth-card {
    position: relative;
    border-radius: 16px; padding: 1rem 0.9rem 0.8rem; margin-bottom: 0.7rem; min-height: 7.6rem;
    background: linear-gradient(180deg, rgba(38,45,100,0.88), rgba(28,34,82,0.88));
    border: 1px solid rgba(255,255,255,0.06);
    transition: border-color 0.4s, box-shadow 0.4s;
}
.moth-card::before {
    content: ""; position: absolute; left: 14px; right: 14px; top: 0; height: 2px;
    border-radius: 0 0 2px 2px; background: var(--accent, #7d86a8); opacity: 0.45;
}
.moth-card:hover {
    border-color: rgba(232,190,130,0.30);
    box-shadow: 0 0 22px rgba(232,170,110,0.12);
}
.t-peaking {--accent: #eab56e;}
.t-building {--accent: #8f93f2;}
.t-fading {--accent: #a99a96;}
.t-in-flight {--accent: #7f9bb8;}
.t-resting {--accent: #6f77a0;}
.moth-name {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.25rem;
            font-weight: 600; line-height: 1.15; color: #e8dec6; min-height: 2.3rem;}
.moth-tag {font-size: 0.7rem; letter-spacing: 1px; text-transform: uppercase;
           color: #cdbb94; opacity: 0.75; margin-top: 0.15rem;}
.strip {display: flex; align-items: flex-end; gap: 2px; height: 26px; margin-top: 0.7rem;}
.bar {flex: 1; background: rgba(143,147,242,0.35); border-radius: 1px;}
.bar.now {background: #e2c58f;}
.ini {display: flex; gap: 2px; font-size: 0.55rem; opacity: 0.45; margin-top: 2px;}
.ini span {flex: 1; text-align: center;}

/* small buttons: Details, Show more, Reset */
[class*="st-key-det_"] button, .st-key-morebtn button, .st-key-resetbtn button {
    background: transparent; border: 1px solid rgba(255,214,140,0.26); color: #e6d3a8;
    font-size: 0.78rem; padding: 0.15rem 0.7rem; min-height: 0; border-radius: 10px;
}
[class*="st-key-det_"] button {width: 100%; margin-top: -0.4rem; margin-bottom: 0.9rem;}
[class*="st-key-det_"] button:hover, .st-key-morebtn button:hover, .st-key-resetbtn button:hover {
    border-color: rgba(255,214,140,0.65); background: rgba(255,214,140,0.08); color: #f6dfae;
}

/* the drawers (expanders) */
[data-testid="stExpander"] details {
    border: 1px solid rgba(255,214,140,0.16); border-radius: 14px; background: rgba(0,0,0,0.10);
}
[data-testid="stExpander"] summary {color: #e6d3a8;}

/* the seven-night outlook */
.nights {display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 0.6rem;
         margin: 0.4rem 0 0.6rem 0;}
@media (max-width: 760px) {.nights {grid-template-columns: repeat(4, minmax(0, 1fr));}}
.night {
    background: linear-gradient(180deg, rgba(38,45,100,0.80), rgba(28,34,82,0.80));
    border: 1px solid rgba(255,255,255,0.06); border-radius: 14px;
    padding: 0.7rem 0.3rem 0.6rem 0.3rem; text-align: center;
}
.n-day {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.05rem;
        font-weight: 600; color: #e8dec6;}
.n-date {font-size: 0.7rem; opacity: 0.55; margin-bottom: 0.4rem;}
.n-pct {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.25rem;
        font-weight: 600; color: #c8cde8; margin-top: 0.3rem;}
.n-pct.good {color: #ffd68c;}
.n-sub {font-size: 0.68rem; opacity: 0.6;}

/* the two big panels (inputs and graph): solid indigo-slate slabs, lighter than the page,
   with a soft firefly-gold glow */
[data-testid="stVerticalBlockBorderWrapper"],
.st-key-inputs, .st-key-graph {
    position: relative;
    background: linear-gradient(180deg, #29365a 0%, #1e2946 100%) !important;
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

/* the details pop-up */
div[role="dialog"] {border: 1px solid rgba(255,214,140,0.38); border-radius: 20px;}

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
            'Pick a night and see how it compares with a typical one.</div>',
            unsafe_allow_html=True)

model, normals = load_model()
piv, meta = load_species()

TODAY = pd.Timestamp.now(tz="America/Chicago").date()
st.session_state.setdefault("picked", TODAY)
st.session_state.setdefault("when", "Tonight")
st.session_state.setdefault("when_last", "Tonight")
st.session_state.setdefault("fc_id", 0)

# The real forecast loads on its own
try:
    fc_list = get_forecast()
except Exception:
    fc_list = None
fc_by_date = {d["date"]: d for d in fc_list} if fc_list else {}
stats = night_stats(model, normals, fc_list) if fc_list else []

with st.container(border=True, key="inputs"):
    card_slot = st.empty()  # the date card is filled in below, once the result is known

    when = st.pills("When", WHEN, selection_mode="single", key="when",
                    label_visibility="collapsed", on_change=hold, args=("when",))
    when = when or st.session_state["when_last"]
    is_open = when == "Pick a date"

    sel_date = None
    if when == "Tonight":
        sel_date = TODAY
    elif when == "Tomorrow":
        sel_date = TODAY + timedelta(days=1)
    elif when == "This weekend":
        sel_date = TODAY + timedelta(days=(5 - TODAY.weekday()) % 7)

    # This box is always on the page. A small script in the browser opens and closes it.
    picked = st.session_state["picked"]
    reveal = st.container(key="pickreveal")
    with reveal:
        st.markdown('<div class="rv-title">Choose a month, then a night</div>',
                    unsafe_allow_html=True)
        months = [(TODAY.year + (TODAY.month - 1 + k) // 12,
                   (TODAY.month - 1 + k) % 12 + 1) for k in range(3)]
        mlabels = [f"{MONTHS[m - 1]} {y}" for y, m in months]
        if "pm" not in st.session_state:
            lab = f"{MONTHS[picked.month - 1]} {picked.year}"
            st.session_state["pm"] = lab if lab in mlabels else mlabels[0]
            st.session_state["pm_last"] = st.session_state["pm"]
        pm = st.pills("Month", mlabels, selection_mode="single", key="pm",
                      label_visibility="collapsed", on_change=hold, args=("pm",))
        y, m = months[mlabels.index(pm)] if pm in mlabels else months[0]

        first = TODAY.day if (y, m) == (TODAY.year, TODAY.month) else 1
        last = calendar.monthrange(y, m)[1]
        dlabels = [str(d) for d in range(first, last + 1)]
        dkey = f"pd_{y}_{m}"
        if (dkey not in st.session_state and (picked.year, picked.month) == (y, m)
                and str(picked.day) in dlabels):
            st.session_state[dkey] = str(picked.day)
            st.session_state[dkey + "_last"] = str(picked.day)
        day = st.pills("Night", dlabels, selection_mode="single", key=dkey,
                       label_visibility="collapsed", on_change=hold, args=(dkey,))
        if day:
            st.session_state["picked"] = date(y, m, int(day))

        good = [x for x in stats if x["chg"] >= 0.25]
        if good:
            names_ = ", ".join(f"{x['date']:%a %b} {x['date'].day}" for x in good)
            st.caption(f"Standout nights this week: {names_}.")

    if is_open:
        sel_date = st.session_state["picked"]

    month = sel_date.month
    month_name = MONTHS[month - 1]
    tag_key = str(sel_date)
    fid = st.session_state["fc_id"]

    fc = fc_by_date.get(sel_date)
    normal_f = normals.loc[month, "temperature_2m_mean"] * 9 / 5 + 32
    normal_cloud = normals.loc[month, "cloud_cover_mean"]

    if fc:
        bits = [f"{fc['temp_c'] * 9 / 5 + 32:.0f}°F average"]
        if fc["cloud"] is not None:
            bits.append(f"{fc['cloud']:.0f}% cloud")
        bits.append("rain" if (fc["precip"] or 0) >= 1 else "no rain")
        st.caption(f"Using the forecast for {sel_date:%b} {sel_date.day}: " + ", ".join(bits) + ".")
    elif fc_list is None:
        st.caption("Couldn't reach the forecast service, so conditions start at normal.")
    else:
        st.caption("That date is outside the forecast window, so conditions start at normal.")

    with st.expander("Adjust conditions"):
        a1, a2 = st.columns(2)
        tdef = fc["temp_c"] * 9 / 5 + 32 if fc else normal_f
        cdef = fc["cloud"] if fc and fc["cloud"] is not None else normal_cloud
        with a1:
            temp_f = st.slider(
                f"Average temperature (°F). Normal is {normal_f:.0f}°F",
                -5, 112, int(np.clip(round(tdef), -5, 112)),
                key=f"temp_{month}_{tag_key}_{fid}",
                help="The daily average, day and night combined, not the high.")
            rainy = st.checkbox(
                "Rain expected", value=bool(fc and (fc["precip"] or 0) >= 1),
                key=f"rain_{tag_key}_{fid}", help="1 mm or more over the day.")
        with a2:
            cloud = st.slider(
                f"Cloud cover (%). Normal is {normal_cloud:.0f}%",
                0, 100, int(np.clip(round(cdef), 0, 100)),
                key=f"cloud_{month}_{tag_key}_{fid}")
            mdef = int(round(moon_illum(moon_phase(sel_date)) * 100 / 5) * 5)
            moon_pct = st.slider(
                "Moon illumination (%)", 0, 100, mdef, 5, key=f"moon_{tag_key}_{fid}",
                help="0 is a new moon and 100 is a full moon. It fills in from the date.")
        if fc:
            st.button("Reset to forecast", on_click=reset_conditions, key="resetbtn")

moon = moon_pct / 100
temp_anom_c = (temp_f - normal_f) / 1.8
cloud_anom = cloud - normal_cloud
base = predict(model, month, 0.0, False, 0.0, 0.5)
pred = predict(model, month, temp_anom_c, rainy, cloud_anom, moon)
change = np.exp(pred - base) - 1

card_slot.markdown(date_card_html(sel_date, change, TODAY, is_open), unsafe_allow_html=True)
st.markdown(moon_html(moon), unsafe_allow_html=True)
fireflies(change)

tab_now, tab_moths, tab_why = st.tabs(["Forecast", "Moths", "Why"])

# ------------------------------------------------------------ forecast tab
with tab_now:
    note = ""
    if change >= 0.25:
        bg = "radial-gradient(circle at 50% 40%, #38476f 0%, #1e2946 78%)"
        glow = "0 0 44px rgba(255,214,140,0.20), 0 0 0 1px rgba(255,214,140,0.30)"
        emoji, verdict = "✦", "Better than a typical day this month"
        note = "Worth setting up a light and a white sheet."
    elif change >= -0.10:
        bg = "radial-gradient(circle at 50% 40%, #303f66 0%, #1e2946 78%)"
        glow = "0 0 26px rgba(143,160,214,0.14), 0 0 0 1px rgba(255,214,140,0.16)"
        emoji, verdict = "✧", "About a typical day for this month"
    else:
        bg = "radial-gradient(circle at 50% 40%, #29365a 0%, #1c2742 78%)"
        glow = "0 0 12px rgba(140,150,170,0.10), 0 0 0 1px rgba(255,214,140,0.08)"
        emoji, verdict = "·", "Below a typical day this month"

    note_html = f'<div class="result-note">{note}</div>' if note else ""
    st.markdown(
        f'<div class="result-card" style="background:{bg}; box-shadow:{glow}; color:#f2e8d0;">'
        f'<div class="result-number">{emoji} {change:+.0%}</div>'
        f'<div class="result-label">{verdict}</div>{note_html}</div>',
        unsafe_allow_html=True)
    st.caption("Compared with a dry day in the same month with normal temperature and cloud cover.")

    if stats:
        st.subheader("The next seven nights")
        st.markdown(nights_html(stats, TODAY), unsafe_allow_html=True)
        st.caption("Forecast from Open-Meteo, with the real moon phase for each night.")

# ------------------------------------------------------------ moths tab
with tab_moths:
    if sel_date == TODAY:
        heading = "Likely out tonight"
    else:
        heading = f"Likely out on {sel_date:%b} {sel_date.day}"
    st.subheader(heading)

    f1, f2 = st.columns([3, 2])
    q = f1.text_input("Find a moth", placeholder="Find a moth: try Polyphemus or hawk moth",
                      key="q", label_visibility="collapsed")
    groups = sorted(set(meta["group"]))
    grp_sel = f2.selectbox("Moth group", ["All groups"] + groups, key="grp",
                           label_visibility="collapsed")

    names = list(meta.index)
    if grp_sel != "All groups":
        names = [s for s in names if meta.loc[s, "group"] == grp_sel]
    if q.strip():
        ql = q.strip().lower()
        names = [s for s in names
                 if ql in f"{meta.loc[s, 'name']} {s} {meta.loc[s, 'group']} {meta.loc[s, 'family']}".lower()]
    filtered = bool(q.strip()) or grp_sel != "All groups"
    more = st.session_state.get("more", False)
    limit = 8 if (filtered or more) else 4

    shift = float(np.clip(SHIFT_PER_C * temp_anom_c, -1, 1)) if month in COOL else 0.0
    cards = likely_out(piv, meta, month, shift, names, limit)
    if not cards:
        st.info("No moths match that search. Try a shorter name or another group.")

    for start in range(0, len(cards), 4):
        cols = st.columns(4)
        for col, (nm, sci, grp, tag) in zip(cols, cards[start:start + 4]):
            with col:
                st.markdown(card_html(nm, tag, piv.loc[sci], month), unsafe_allow_html=True)
                if st.button("Details", key=f"det_{sci}"):
                    open_details(sci, nm, grp, piv.loc[sci], month)

    if not filtered and cards:
        st.button("Show fewer" if more else "Show more moths", on_click=toggle_more,
                  key="morebtn")
    st.caption("Most often photographed in this month, 2020-2025. This is not a count of "
               "how many moths there are.")

# ------------------------------------------------------------ why tab
with tab_why:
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
    label_txt = alt.Chart(here).mark_text(
        dy=-24, color=IVORY, fontSize=15, fontWeight="bold").encode(
        x="temp:Q", y="change:Q", text="label:N")

    chart = (area + zero_rule + normal_rule + line + hover + halo + dot + label_txt).properties(
        height=320, width="container"
    ).configure(background="rgba(0,0,0,0)").configure_view(stroke=None).configure_axis(
        labelColor="#e6d3a8", titleColor="#e6d3a8", titleFontWeight="normal",
        gridColor="rgba(255,214,140,0.10)", domainColor="rgba(255,214,140,0.30)",
        tickColor="rgba(255,214,140,0.30)")
    chart_box.altair_chart(chart, theme=None)
    chart_box.caption("The glowing dot is your current forecast. Dotted lines mark a typical "
                      "day and this month's normal temperature. Rain, cloud and moon are held "
                      "at your settings.")
    if month in COOL:
        chart_box.write("In the cool months, warm spells wake moths up: each 10°F above normal "
                        "is worth roughly +40%.")
    else:
        chart_box.write("In the warm months, temperature barely matters. Rain and clouds are "
                        "the main weather factors.")

    with st.expander("How does this work?"):
        st.write(
            "The forecast number comes from a regression model trained on iNaturalist moth "
            "sightings in the Dallas-Fort Worth area from 2020 to 2025, matched with daily "
            "weather from Open-Meteo. It predicts each day's share of all iNaturalist "
            "observations that were moths, after removing City Nature Challenge and "
            "National Moth Week days. Temperature is the daily average, not the high. "
            "The seven-night outlook feeds the real forecast and moon phase for each night "
            "through the same model.")
        st.write(
            "The species cards rank the 80 most-photographed moths by how often each was "
            "photographed in the chosen month. In the cool months, a warm spell shifts the "
            "ranking toward the following month's moths and a cold snap shifts it back. "
            "The size of that shift (about 4 to 5 days per °C) is an assumption, not a "
            "fitted value. Photos in the details pop-up come from iNaturalist and are shown "
            "only when they carry an open license, with the photographer's credit. The "
            "drifting lights and moon glow are decoration: more and brighter lights mean a "
            "better forecast, some drift behind the panels and some in front, they move away "
            "from your cursor, and a few gather around a card when you hover it. Sightings "
            "reflect observer behavior as well as moth activity, so treat everything here as "
            "a statistical estimate, not a guarantee.")
        st.markdown("[View the code and write-up on GitHub](https://github.com/chloeroseelia/degree-days)")