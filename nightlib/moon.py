import numpy as np
import pandas as pd

from .config import SYNODIC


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