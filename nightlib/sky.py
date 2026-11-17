"""Sun and moon positions for Dallas-Fort Worth, in plain Python and numpy.

The moon uses the biggest terms of Jean Meeus's lunar series (Astronomical Algorithms,
chapter 47), good to a few hundredths of a degree. That is plenty for rise and set times
to within a couple of minutes. The sun uses the standard low-precision formula.
"""
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

import numpy as np

LAT, LON = 32.8, -97.0          # central Dallas-Fort Worth, degrees (east is positive)
TZ = ZoneInfo("America/Chicago")
MOON_H0 = 0.125                 # the moon's centre counts as risen above this altitude
DARK_SUN = -6.0                 # sun this far below the horizon: civil twilight is over

# D, M, M', F, coefficient (millionths of a degree) for longitude
_LON = [
    (0, 0, 1, 0, 6288774), (2, 0, -1, 0, 1274027), (2, 0, 0, 0, 658314),
    (0, 0, 2, 0, 213618), (0, 1, 0, 0, -185116), (0, 0, 0, 2, -114332),
    (2, 0, -2, 0, 58793), (2, -1, -1, 0, 57066), (2, 0, 1, 0, 53322),
    (2, -1, 0, 0, 45758), (0, 1, -1, 0, -40923), (1, 0, 0, 0, -34720),
    (0, 1, 1, 0, -30383), (2, 0, 0, -2, 15327), (0, 0, 1, 2, -12528),
    (0, 0, 1, -2, 10980), (4, 0, -1, 0, 10675), (0, 0, 3, 0, 10034),
    (4, 0, -2, 0, 8548), (2, 1, -1, 0, -7888), (2, 1, 0, 0, -6766),
    (1, 0, -1, 0, -5163), (1, 1, 0, 0, 4987), (2, -1, 1, 0, 4036),
    (2, 0, 2, 0, 3994), (4, 0, 0, 0, 3861), (2, 0, -3, 0, 3665),
    (0, 1, -2, 0, -2689), (2, 0, -1, 2, -2602), (2, -1, -2, 0, 2390),
    (1, 0, 1, 0, -2348), (2, -2, 0, 0, 2236), (0, 1, 2, 0, -2120),
    (0, 2, 0, 0, -2069), (2, -2, -1, 0, 2048),
]
# the same for latitude
_LAT = [
    (0, 0, 0, 1, 5128122), (0, 0, 1, 1, 280602), (0, 0, 1, -1, 277693),
    (2, 0, 0, -1, 173237), (2, 0, -1, 1, 55413), (2, 0, -1, -1, 46271),
    (2, 0, 0, 1, 32573), (0, 0, 2, 1, 17198), (2, 0, 1, -1, 9266),
    (0, 0, 2, -1, 8822), (2, -1, 0, -1, 8216), (2, 0, -2, -1, 4324),
    (2, 0, 1, 1, 4200), (2, 1, 0, -1, -3359),
]


def _jd(t_utc):
    """Julian day numbers for an array of datetime64 values in UTC."""
    return t_utc.astype("datetime64[s]").astype("int64") / 86400.0 + 2440587.5


def _moon_ecliptic(jd):
    """Moon's ecliptic longitude and latitude in degrees."""
    T = (jd - 2451545.0) / 36525.0
    r = np.radians
    Lp = 218.3164477 + 481267.88123421 * T
    D = r(297.8501921 + 445267.1114034 * T)
    M = r(357.5291092 + 35999.0502909 * T)
    Mp = r(134.9633964 + 477198.8675055 * T)
    F = r(93.2720950 + 483202.0175233 * T)
    A1 = r(119.75 + 131.849 * T)
    A2 = r(53.09 + 479264.290 * T)
    A3 = r(313.45 + 481266.484 * T)
    E = 1 - 0.002516 * T - 0.0000074 * T * T
    sl = np.zeros_like(T)
    sb = np.zeros_like(T)
    for d, m, mp, f, c in _LON:
        sl += c * E ** abs(m) * np.sin(d * D + m * M + mp * Mp + f * F)
    for d, m, mp, f, c in _LAT:
        sb += c * E ** abs(m) * np.sin(d * D + m * M + mp * Mp + f * F)
    Lp_r = r(Lp)
    sl += 3958 * np.sin(A1) + 1962 * np.sin(Lp_r - F) + 318 * np.sin(A2)
    sb += (-2235 * np.sin(Lp_r) + 382 * np.sin(A3) + 175 * np.sin(A1 - F)
           + 175 * np.sin(A1 + F) + 127 * np.sin(Lp_r - Mp) - 115 * np.sin(Lp_r + Mp))
    return (Lp + sl / 1e6) % 360.0, sb / 1e6


def _ecl_to_eq(lam, beta, jd):
    T = (jd - 2451545.0) / 36525.0
    eps = np.radians(23.439291 - 0.0130042 * T)
    lam, beta = np.radians(lam), np.radians(beta)
    ra = np.arctan2(np.sin(lam) * np.cos(eps) - np.tan(beta) * np.sin(eps), np.cos(lam))
    dec = np.arcsin(np.sin(beta) * np.cos(eps) + np.cos(beta) * np.sin(eps) * np.sin(lam))
    return ra, dec


def _sun_eq(jd):
    n = jd - 2451545.0
    L = 280.460 + 0.9856474 * n
    g = np.radians(357.528 + 0.9856003 * n)
    lam = L + 1.915 * np.sin(g) + 0.020 * np.sin(2 * g)
    return _ecl_to_eq(lam % 360.0, np.zeros_like(lam), jd)


def _altitude(ra, dec, jd):
    gmst = 280.46061837 + 360.98564736629 * (jd - 2451545.0)
    ha = np.radians(gmst + LON) - ra
    lat = np.radians(LAT)
    return np.degrees(np.arcsin(np.sin(lat) * np.sin(dec) + np.cos(lat) * np.cos(dec) * np.cos(ha)))


def sun_altitude(jd):
    ra, dec = _sun_eq(jd)
    return _altitude(ra, dec, jd)


def moon_altitude(jd):
    lam, beta = _moon_ecliptic(jd)
    ra, dec = _ecl_to_eq(lam, beta, jd)
    return _altitude(ra, dec, jd)


def _runs(mask):
    """Start and end index of each stretch of True values."""
    out, start = [], None
    for i, v in enumerate(mask):
        if v and start is None:
            start = i
        elif not v and start is not None:
            out.append((start, i))
            start = None
    if start is not None:
        out.append((start, len(mask)))
    return out


@lru_cache(maxsize=64)
def night_sky(d):
    """Sun and moon for the evening of date d, from 3 pm until 10 am the next morning.

    Times are naive Dallas local times. Returns a dict with
      night      (dusk, dawn) when the sun is below -6 degrees, or None
      moon_up    list of (start, end) when the moon is above the horizon
      dark       list of (start, end) when it is night and the moon is down
      dark_hours total length of the dark stretches
      moon_rise, moon_set   the moon's rise and set in the window (or None)
    """
    start_local = datetime(d.year, d.month, d.day, 15, 0, tzinfo=TZ)
    start_utc = start_local.astimezone(timezone.utc)
    minutes = 19 * 60
    t_utc = np.datetime64(start_utc.replace(tzinfo=None)) + np.arange(minutes) * np.timedelta64(1, "m")
    jd = _jd(t_utc)
    sun = sun_altitude(jd)
    moon = moon_altitude(jd)

    def local(i):
        return (start_utc + timedelta(minutes=int(i))).astimezone(TZ).replace(tzinfo=None)

    def spans(mask):
        return [(local(a), local(b)) for a, b in _runs(mask)]

    is_night = sun < DARK_SUN
    moon_above = moon > MOON_H0
    dark = spans(is_night & ~moon_above)
    nights = spans(is_night)
    rise = set_ = None
    for i in range(1, minutes):
        if moon_above[i] and not moon_above[i - 1] and rise is None:
            rise = local(i)
        if not moon_above[i] and moon_above[i - 1] and set_ is None:
            set_ = local(i)
    hours = sum((b - a).total_seconds() for a, b in dark) / 3600
    return {"night": (nights[0][0], nights[-1][1]) if nights else None,
            "moon_up": spans(moon_above), "dark": dark, "dark_hours": hours,
            "moon_rise": rise, "moon_set": set_}
