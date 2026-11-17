import calendar
from datetime import date, timedelta

import numpy as np
import pandas as pd
import streamlit as st

from nightlib.config import (ASSETS, COOL, EXPLAIN_CARDS, EXPLAIN_MODEL, EXPLAIN_RANGE,
                             MONTHS, SHIFT_PER_C)
from nightlib.forecast import get_forecast
from nightlib.hourly import get_hourly
from nightlib.model import change_with_ci, load_model, night_stats, predict
from nightlib.moon import moon_illum, moon_phase
from nightlib.sky import night_sky
from nightlib.skyview import EXPLAIN_SKY, night_panel_html, render_hours
from nightlib.species import likely_out, load_species
from nightlib.widgets import (card_html, date_card_html, field_guide, inject_scripts,
                              moon_html, moth_of_the_night, nights_html, open_details,
                              result_html, temperature_chart)

CHIPS = ["Tonight", "Tomorrow", "This weekend"]


# ---------------------------------------------------------------- callbacks
def pick_chip():
    v = st.session_state.get("when")
    if v is None:  # clicked off: put the previous choice back
        v = st.session_state.get("when_last", "Tonight")
    st.session_state["when_last"] = v
    st.session_state["mode"] = "chip"


def pick_night(key, y, m):
    v = st.session_state.get(key)
    if v:
        st.session_state["picked"] = date(y, m, int(v))
        st.session_state["mode"] = "pick"


def hold(key):
    """If a pill is clicked off, put the previous choice back so something stays selected."""
    v = st.session_state.get(key)
    if v is None:
        st.session_state[key] = st.session_state.get(key + "_last")
    else:
        st.session_state[key + "_last"] = v


def reset_conditions():
    st.session_state["fc_id"] = st.session_state.get("fc_id", 0) + 1


def toggle_more():
    st.session_state["more"] = not st.session_state.get("more", False)


# ---------------------------------------------------------------- page
st.set_page_config(page_title="Moth Night Forecast", page_icon="✦")
st.markdown(f"<style>{(ASSETS / 'style.css').read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True)

st.title("Moth Night Forecast")
st.markdown('<div class="subtitle">How good will moth-watching be in Dallas-Fort Worth? '
            'Pick a night and see how it compares with a typical one.</div>',
            unsafe_allow_html=True)

model, normals = load_model()
piv, meta = load_species()

TODAY = pd.Timestamp.now(tz="America/Chicago").date()
st.session_state.setdefault("picked", TODAY)
st.session_state.setdefault("mode", "chip")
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

    # The chips. When a night is picked in the drawer below, no chip is highlighted.
    st.session_state["when"] = (st.session_state["when_last"]
                                if st.session_state["mode"] == "chip" else None)
    st.pills("When", CHIPS, selection_mode="single", key="when",
             label_visibility="collapsed", on_change=pick_chip)

    # "Pick a date" is a normal drawer, so it opens and closes in the browser exactly like
    # "Adjust conditions", with no page refresh.
    picked = st.session_state["picked"]
    with st.expander("Pick a date"):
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
        keep = (str(picked.day) if st.session_state["mode"] == "pick"
                and (picked.year, picked.month) == (y, m)
                and str(picked.day) in dlabels else None)
        st.session_state[dkey] = keep
        st.pills("Night", dlabels, selection_mode="single", key=dkey,
                 label_visibility="collapsed", on_change=pick_night, args=(dkey, y, m))

        good = [x for x in stats if x["chg"] >= 0.25]
        if good:
            names_ = ", ".join(f"{x['date']:%a %b} {x['date'].day}" for x in good)
            st.caption(f"Standout nights this week: {names_}.")

    if st.session_state["mode"] == "chip":
        chip = st.session_state["when_last"]
        if chip == "Tomorrow":
            sel_date = TODAY + timedelta(days=1)
        elif chip == "This weekend":
            sel_date = TODAY + timedelta(days=(5 - TODAY.weekday()) % 7)
        else:
            sel_date = TODAY
    else:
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

# The 95% range. If anything goes wrong here, the page still works without it.
try:
    _c, _lo, _hi = change_with_ci(model, month, temp_anom_c, rainy, cloud_anom, moon)
    ci_lo, ci_hi = float(_lo[0]), float(_hi[0])
except Exception:
    ci_lo = ci_hi = None

# The dark window and the hourly temperatures. Either can fail without breaking the page.
try:
    sky = night_sky(sel_date)
except Exception:
    sky = None
try:
    hourly = get_hourly()
except Exception:
    hourly = None

shift = float(np.clip(SHIFT_PER_C * temp_anom_c, -1, 1)) if month in COOL else 0.0

card_slot.markdown(
    date_card_html(sel_date, change, TODAY, False) + night_panel_html(sky, hourly, sel_date),
    unsafe_allow_html=True)
st.markdown(moon_html(moon), unsafe_allow_html=True)
inject_scripts(change)

tab_now, tab_moths, tab_learn, tab_why = st.tabs(["Forecast", "Moths", "Learn", "Why"])

# ------------------------------------------------------------ forecast tab
with tab_now:
    st.markdown(result_html(change, ci_lo, ci_hi), unsafe_allow_html=True)
    st.caption("Compared with a dry day in the same month with normal temperature and cloud "
               "cover. The range shows how sure the model is about these conditions. A single "
               "night varies more.")

    if hourly and sky:
        st.subheader(f"Hour by hour, {sel_date:%b} {sel_date.day}")
        if not render_hours(hourly, sky, sel_date):
            st.caption("The hourly forecast doesn't reach that night yet.")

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

# ------------------------------------------------------------ learn tab
with tab_learn:
    moth_of_the_night(likely_out(piv, meta, month, shift, list(meta.index), 8), sel_date)
    st.divider()
    field_guide(meta)

# ------------------------------------------------------------ why tab
with tab_why:
    chart_box = st.container(border=True, key="graph")
    chart_box.subheader(f"How temperature changes things in {month_name}")
    chart_box.altair_chart(
        temperature_chart(model, month, normal_f, temp_f, rainy, cloud_anom, moon, base, change),
        theme=None)
    chart_box.caption("The glowing dot is your current forecast, and the soft band is its 95% "
                      "range. Dotted lines mark a typical day and this month's normal "
                      "temperature. Rain, cloud and moon are held at your settings.")
    if month in COOL:
        chart_box.write("In the cool months, warm spells wake moths up: each 10°F above normal "
                        "is worth roughly +40%.")
    else:
        chart_box.write("In the warm months, temperature barely matters. Rain and clouds are "
                        "the main weather factors.")

    with st.expander("How does this work?"):
        st.write(EXPLAIN_MODEL)
        st.write(EXPLAIN_RANGE)
        st.write(EXPLAIN_CARDS)
        st.write(EXPLAIN_SKY)
        st.markdown("[View the code and write-up on GitHub](https://github.com/chloeroseelia/degree-days)")
