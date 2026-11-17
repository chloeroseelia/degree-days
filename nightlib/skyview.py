"""Drawing the dark window and the best hour."""
from datetime import datetime, timedelta

import altair as alt
import pandas as pd
import streamlit as st

EXPLAIN_SKY = (
    "The dark window is the part of the night when the sun is more than 6 degrees below "
    "the horizon and the moon is below it too. Moths that come to lights are easiest to "
    "see and photograph then. The sun and moon positions are worked out from standard "
    "astronomy formulas for central Dallas-Fort Worth, accurate to a couple of minutes. "
    "The best-hour highlight picks the warmest three hours after dark in the hourly "
    "forecast. That is a rule of thumb: the model itself only looks at whole days, so it "
    "cannot say which hour is best."
)


def _t(x):
    return x.strftime("%I:%M %p").lstrip("0").lower()


def _h(x):
    return x.strftime("%I %p").lstrip("0").lower()


def _inside(spans, t):
    return any(a <= t < b for a, b in spans)


def _dot(dark):
    glow = '<circle cx="11" cy="11" r="8" fill="#ffd68c" opacity="0.3"/>' if dark else ""
    color = "#ffd68c" if dark else "#6d7298"
    return (f'<svg width="22" height="22" viewBox="0 0 22 22">{glow}'
            f'<circle cx="11" cy="11" r="3.5" fill="{color}"/></svg>')


def night_panel_html(sky, hourly, d):
    """Thirteen hour dots (6 pm to 6 am) and three tiles: dark from, dark for, best hour."""
    if not sky or not sky.get("night"):
        return ""
    dusk, dawn = sky["night"]
    temps = {t: v * 9 / 5 + 32 for t, v in (hourly or [])}
    start = datetime(d.year, d.month, d.day, 18)
    dots = []
    for i in range(13):
        t = start + timedelta(hours=i)
        mid = t + timedelta(minutes=30)
        dark = _inside(sky["dark"], mid)
        if dark:
            state = "dark, moon down"
        elif mid < dusk or mid >= dawn:
            state = "twilight"
        else:
            state = "moon up"
        tip = f"{_h(t)} · {state}" + (f" · {temps[t]:.0f}°F" if t in temps else "")
        dots.append(f'<span class="nt-dot" title="{tip}" data-tip="{tip}">{_dot(dark)}</span>')

    dark = sky["dark"]
    if dark:
        longest = max(dark, key=lambda s: s[1] - s[0])
        from_v, from_s = _t(longest[0]), "to " + _t(longest[1])
        for_v = f"{sky['dark_hours']:.1f} hrs"
        for_s = "no moon in the sky"
    else:
        from_v, from_s, for_v, for_s = "None", "moon up all night", "0 hrs", "no fully dark hours"

    best_v, best_s = "n/a", "no hourly forecast"
    after = [(t, v) for t, v in sorted(temps.items())
             if dusk <= t <= dawn and t.date() >= d and t <= dawn]
    if len(after) >= 3:
        i, _ = best_stretch(after)
        t, v = after[i + 1]
        best_v, best_s = _h(t), f"about {v:.0f}°F"

    def tile(k, v, s):
        return (f'<div class="nt-tile"><div class="nt-k">{k}</div>'
                f'<div class="nt-v">{v}</div><div class="nt-s">{s}</div></div>')

    return ('<div class="nt"><div class="nt-dots">' + "".join(dots) + '</div>'
            '<div class="nt-axis"><span>6 pm</span><span>midnight</span><span>6 am</span></div>'
            '<div class="nt-tiles">' + tile("Dark from", from_v, from_s)
            + tile("Dark for", for_v, for_s) + tile("Best hour", best_v, best_s)
            + '</div></div>')


def best_stretch(points, hours=3):
    """The warmest run of `hours` consecutive hourly points, as (start index, mean temp)."""
    best = None
    for i in range(len(points) - hours + 1):
        m = sum(v for _, v in points[i:i + hours]) / hours
        if best is None or m > best[1]:
            best = (i, m)
    return best


def render_hours(hourly, sky, d):
    """Tonight's temperature curve with the warmest stretch after dark highlighted."""
    if not hourly or not sky or not sky.get("night"):
        return False
    dusk, dawn = sky["night"]
    pts = [(t, v * 9 / 5 + 32) for t, v in hourly
           if dusk - timedelta(hours=1) <= t <= dawn + timedelta(hours=1)]
    if len(pts) < 4:
        return False
    after = [(t, v) for t, v in pts if dusk <= t <= dawn]
    best = best_stretch(after) if len(after) >= 3 else None

    df = pd.DataFrame({"time": [t for t, _ in pts], "temp": [v for _, v in pts]})
    lo, hi = df["temp"].min() - 3, df["temp"].max() + 3
    x = alt.X("time:T", title=None, axis=alt.Axis(format="%-I %p", tickCount=8))
    y = alt.Y("temp:Q", title="°F", scale=alt.Scale(domain=[lo, hi], nice=False))
    layers = []
    if sky["dark"]:
        band = pd.DataFrame([{"a": a, "b": b} for a, b in sky["dark"]])
        layers.append(alt.Chart(band).mark_rect(color="#8f93f2", opacity=0.10).encode(
            x="a:T", x2="b:T"))
    if best:
        i, _ = best
        w = pd.DataFrame({"a": [after[i][0]], "b": [after[i + 2][0]]})
        layers.append(alt.Chart(w).mark_rect(color="#ffd68c", opacity=0.22).encode(
            x="a:T", x2="b:T"))
    layers.append(alt.Chart(df).mark_line(color="#e6d3a8", strokeWidth=2.5,
                                          interpolate="monotone").encode(x=x, y=y))
    layers.append(alt.Chart(df).mark_circle(color="#ffd68c", size=45).encode(
        x=x, y=y, tooltip=[alt.Tooltip("time:T", title="Hour", format="%-I %p"),
                           alt.Tooltip("temp:Q", title="°F", format=".0f")]))
    chart = alt.layer(*layers).properties(height=210, width="container").configure(
        background="rgba(0,0,0,0)").configure_view(stroke=None).configure_axis(
        labelColor="#e6d3a8", titleColor="#e6d3a8", gridColor="rgba(255,214,140,0.08)",
        domainColor="rgba(255,214,140,0.30)", tickColor="rgba(255,214,140,0.30)")
    st.altair_chart(chart, theme=None)
    if best:
        i, m = best
        st.caption(f"Warmest stretch after dark: {_t(after[i][0])} to "
                   f"{_t(after[i + 2][0] + timedelta(hours=1))}, around {m:.0f}°F. "
                   "Warmer hours usually mean more moths on the wing. Shaded blue is the "
                   "moon-free dark.")
    return True
