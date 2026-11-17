import json
from datetime import timedelta
from html import escape

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from .config import (ASSETS, FAMILY_NAMES, FIELD_GUIDE, FIELD_GUIDE_NOTE, LICENSES,
                     MONTHS, SYNODIC)
from .model import change_with_ci, predict
from .moon import moon_illum, moon_phase, moon_svg, phase_name
from .species import species_photo, species_story

IVORY, PERI, MUTED = "#ffd68c", "#8f93f2", "#9a9288"


def moth_count(change):
    """How many painted moths flutter around the lights."""
    if change >= 0.25:
        return int(np.clip(round(2 + 5 * change), 2, 7))
    if change >= 0.0:
        return 1
    return 0


def inject_scripts(change):
    """More and brighter lights on good nights, plus a few painted moths. The scripts are
    loaded from the assets folder and run in the page itself."""
    n = int(np.clip(round(16 + 36 * change), 4, 90))
    brightness = float(np.clip(0.55 + change, 0.35, 1.0))
    fireflies_js = (ASSETS / "fireflies.js").read_text(encoding="utf-8")
    dreamy_js = (ASSETS / "dreamy.js").read_text(encoding="utf-8")
    html = (
        "<script>"
        "const P = window.parent;"
        f"P.__ffcfg = {{n: {n}, b: {brightness:.2f}, m: {moth_count(change)}}};"
        "if (!P.__ff2Started) {"
        "  const s = P.document.createElement('script');"
        f"  s.textContent = {json.dumps(fireflies_js)};"
        "  P.document.head.appendChild(s);"
        "}"
        "if (!P.__ddStarted) {"
        "  const s2 = P.document.createElement('script');"
        f"  s2.textContent = {json.dumps(dreamy_js)};"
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
    marker = f'<span class="dd-state{" on" if is_open else ""}"></span>'
    return (f'<div class="dcard"><div>{svg}</div><div>'
            f'<div class="dc-date">{title}</div><div class="dc-sub">{sub}</div>'
            f'<div class="dc-sub2">{sub2}</div></div>{marker}</div>')


def result_html(change, lo=None, hi=None):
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
    range_html = (f'<div class="result-range">likely {lo:+.0%} to {hi:+.0%}</div>'
                  if lo is not None and hi is not None else "")
    note_html = f'<div class="result-note">{note}</div>' if note else ""
    return (
        f'<div class="result-card" style="background:{bg}; box-shadow:{glow}; color:#f2e8d0;">'
        f'<div class="result-number">{emoji} {change:+.0%}</div>{range_html}'
        f'<div class="result-label">{verdict}</div>{note_html}</div>')


def _style(chart):
    return chart.configure(background="rgba(0,0,0,0)").configure_view(
        stroke=None).configure_axis(
        labelColor="#e6d3a8", titleColor="#e6d3a8", titleFontWeight="normal",
        gridColor="rgba(255,214,140,0.10)", domainColor="rgba(255,214,140,0.30)",
        tickColor="rgba(255,214,140,0.30)")


def temperature_chart(model, month, normal_f, temp_f, rainy, cloud_anom, moon, base, change):
    lo = max(-5, min(int(round(normal_f)) - 25, int(temp_f) - 5))
    hi = min(112, max(int(round(normal_f)) + 25, int(temp_f) + 5))
    xs = np.arange(lo, hi + 1)
    t_anoms = (xs - normal_f) / 1.8
    try:
        ys, los, his = change_with_ci(model, month, t_anoms, rainy, cloud_anom, moon)
    except Exception:
        ys = [np.exp(predict(model, month, t, rainy, cloud_anom, moon) - base) - 1
              for t in t_anoms]
        los = his = None
    curve = pd.DataFrame({"temp": xs, "change": ys, "zero": 0.0})
    if los is not None:
        curve["lo"], curve["hi"] = los, his
    here = pd.DataFrame({"temp": [temp_f], "change": [change], "label": [f"{change:+.0%}"]})

    x_enc = alt.X("temp:Q", title="Average daily temperature (°F)",
                  scale=alt.Scale(domain=[lo, hi], nice=False))
    y_enc = alt.Y("change:Q", title="Moth activity vs. a typical day",
                  axis=alt.Axis(format="+.0%"))

    layers = []
    if los is not None:
        y_lo = alt.Y("lo:Q", title="Moth activity vs. a typical day",
                     axis=alt.Axis(format="+.0%"))
        layers.append(alt.Chart(curve).mark_area(color=IVORY, opacity=0.13).encode(
            x=x_enc, y=y_lo, y2="hi:Q"))
    layers.append(alt.Chart(curve).mark_area(color=PERI, opacity=0.18).encode(
        x=x_enc, y=y_enc, y2="zero:Q"))
    layers.append(alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(
        strokeDash=[4, 4], color=MUTED, opacity=0.7).encode(y="y:Q"))
    layers.append(alt.Chart(pd.DataFrame({"x": [normal_f]})).mark_rule(
        strokeDash=[2, 4], color=MUTED, opacity=0.5).encode(x="x:Q"))
    layers.append(alt.Chart(curve).mark_line(color=IVORY, strokeWidth=2.5).encode(
        x=x_enc, y=y_enc))
    layers.append(alt.Chart(curve).mark_circle(opacity=0, size=90).encode(
        x=x_enc, y=y_enc,
        tooltip=[alt.Tooltip("temp:Q", title="Temp (°F)"),
                 alt.Tooltip("change:Q", title="vs. typical day", format="+.0%")]))
    layers.append(alt.Chart(here).mark_circle(color=IVORY, opacity=0.25, size=700).encode(
        x="temp:Q", y="change:Q"))
    layers.append(alt.Chart(here).mark_circle(color=IVORY, size=140).encode(
        x="temp:Q", y="change:Q"))
    layers.append(alt.Chart(here).mark_text(
        dy=-24, color=IVORY, fontSize=15, fontWeight="bold").encode(
        x="temp:Q", y="change:Q", text="label:N"))

    return _style(alt.layer(*layers).properties(height=320, width="container"))


def year_chart(row, month):
    df = pd.DataFrame({"month": MONTHS, "count": [float(row[m]) for m in range(1, 13)],
                       "now": [m == month for m in range(1, 13)]})
    chart = alt.Chart(df).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
        x=alt.X("month:N", sort=MONTHS, title=None),
        y=alt.Y("count:Q", title="Sightings"),
        color=alt.condition("datum.now", alt.value("#ffd68c"), alt.value("#6f78c4")),
        tooltip=[alt.Tooltip("month:N", title="Month"),
                 alt.Tooltip("count:Q", title="Sightings")],
    ).properties(height=220)
    return _style(chart)


def _photo(sci, nm):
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


def open_details(sci, nm, grp, row, month):
    @st.dialog(nm, width="large")
    def _dialog():
        st.caption(f"{sci} · {grp}")
        left, right = st.columns([1, 1])
        with left:
            _photo(sci, nm)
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


def moth_of_the_night(candidates, sel_date):
    """One featured species. It changes from night to night but stays put within a night."""
    top = candidates[:6]
    if not top:
        return
    nm, sci, grp, tag = top[sel_date.toordinal() % len(top)]
    st.subheader("Moth of the night")
    left, right = st.columns([2, 3])
    with left:
        _photo(sci, nm)
    with right:
        st.markdown(
            f'<div class="mon-name">{escape(nm)}</div>'
            f'<div class="mon-sub">{escape(sci)} · {escape(grp)} · {tag}</div>',
            unsafe_allow_html=True)
        try:
            story = species_story(sci)
        except Exception:
            story = "error"
        if story == "error":
            st.caption("Couldn't reach iNaturalist for the story right now.")
        elif story is None or not story["summary"]:
            st.caption("No short description is available for this species yet.")
        else:
            st.write(story["summary"])
            if story.get("wiki"):
                st.caption(f"From Wikipedia, under a CC BY-SA license. [Read more]({story['wiki']})")
        if isinstance(story, dict) and story["similar"]:
            st.write("**Lookalikes:** " + ", ".join(x["name"] for x in story["similar"]))
            st.caption("Suggested by iNaturalist from species that people often confuse with "
                       "this one. Check wing patterns closely before you decide.")


def field_guide(meta):
    st.subheader("A tiny field guide")
    fams = [f for f in meta["family"].value_counts().index if f in FIELD_GUIDE]
    pick = st.selectbox("Browse a moth family", fams, key="fam_pick",
                        format_func=lambda f: f"{FAMILY_NAMES.get(f, f)} ({f})")
    st.markdown(
        f'<div class="guide-card"><div class="guide-title">{escape(FAMILY_NAMES.get(pick, pick))}</div>'
        f'<div class="guide-sci">{escape(pick)}</div><p>{escape(FIELD_GUIDE[pick])}</p></div>',
        unsafe_allow_html=True)
    members = meta[meta["family"] == pick]["name"].tolist()
    if members:
        st.caption("Moths from this family on this page: " + ", ".join(members[:8]) + ".")
    st.caption(FIELD_GUIDE_NOTE)
    st.markdown(f"[Search {pick} on iNaturalist](https://www.inaturalist.org/search?q={pick})")