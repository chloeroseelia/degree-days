/* Sun and moon positions for Dallas-Fort Worth. Plain JavaScript, no libraries.
   The moon uses the biggest terms of Jean Meeus's lunar series (Astronomical Algorithms,
   chapter 47), good to a few hundredths of a degree. The sun uses a low-precision formula.
   This is a straight port of nightlib/sky.py, and it is checked against it. */
(function (root) {
  'use strict';
  const LAT = 32.8, LON = -97.0, TZ = 'America/Chicago';
  const MOON_H0 = 0.125, DARK_SUN = -6.0, RAD = Math.PI / 180;

  const LONT = [
  [0,0,1,0,6288774],
  [2,0,-1,0,1274027],
  [2,0,0,0,658314],
  [0,0,2,0,213618],
  [0,1,0,0,-185116],
  [0,0,0,2,-114332],
  [2,0,-2,0,58793],
  [2,-1,-1,0,57066],
  [2,0,1,0,53322],
  [2,-1,0,0,45758],
  [0,1,-1,0,-40923],
  [1,0,0,0,-34720],
  [0,1,1,0,-30383],
  [2,0,0,-2,15327],
  [0,0,1,2,-12528],
  [0,0,1,-2,10980],
  [4,0,-1,0,10675],
  [0,0,3,0,10034],
  [4,0,-2,0,8548],
  [2,1,-1,0,-7888],
  [2,1,0,0,-6766],
  [1,0,-1,0,-5163],
  [1,1,0,0,4987],
  [2,-1,1,0,4036],
  [2,0,2,0,3994],
  [4,0,0,0,3861],
  [2,0,-3,0,3665],
  [0,1,-2,0,-2689],
  [2,0,-1,2,-2602],
  [2,-1,-2,0,2390],
  [1,0,1,0,-2348],
  [2,-2,0,0,2236],
  [0,1,2,0,-2120],
  [0,2,0,0,-2069],
  [2,-2,-1,0,2048]
  ];
  const LATT = [
  [0,0,0,1,5128122],
  [0,0,1,1,280602],
  [0,0,1,-1,277693],
  [2,0,0,-1,173237],
  [2,0,-1,1,55413],
  [2,0,-1,-1,46271],
  [2,0,0,1,32573],
  [0,0,2,1,17198],
  [2,0,1,-1,9266],
  [0,0,2,-1,8822],
  [2,-1,0,-1,8216],
  [2,0,-2,-1,4324],
  [2,0,1,1,4200],
  [2,1,0,-1,-3359]
  ];

  // ---- Dallas clock helpers (so it works for visitors in any time zone)
  const fmt = new Intl.DateTimeFormat('en-US', {
    timeZone: TZ, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric',
    hour: 'numeric', minute: 'numeric'});
  function chiParts(ms) {
    const o = {};
    for (const p of fmt.formatToParts(new Date(ms))) if (p.type !== 'literal') o[p.type] = +p.value;
    return {y: o.year, m: o.month, d: o.day, h: o.hour % 24, mi: o.minute};
  }
  function dallasToUtc(y, m, d, h, mi) {
    mi = mi || 0;
    for (const off of [5, 6]) {
      const ms = Date.UTC(y, m - 1, d, h + off, mi);
      const p = chiParts(ms);
      if (p.y === y && p.m === m && p.d === d && p.h === h && p.mi === mi) return ms;
    }
    return Date.UTC(y, m - 1, d, h + 6, mi);
  }
  function timeText(ms) {
    const p = chiParts(ms), h12 = p.h % 12 || 12;
    return h12 + ':' + String(p.mi).padStart(2, '0') + ' ' + (p.h < 12 ? 'am' : 'pm');
  }
  function hourText(ms) {
    const p = chiParts(ms), h12 = p.h % 12 || 12;
    return h12 + ' ' + (p.h < 12 ? 'am' : 'pm');
  }
  function hourKey(ms) {
    const p = chiParts(ms), z = n => String(n).padStart(2, '0');
    return p.y + '-' + z(p.m) + '-' + z(p.d) + 'T' + z(p.h) + ':00';
  }

  // ---- astronomy
  function moonEcliptic(jd) {
    const T = (jd - 2451545.0) / 36525.0;
    const Lp = 218.3164477 + 481267.88123421 * T;
    const D = (297.8501921 + 445267.1114034 * T) * RAD;
    const M = (357.5291092 + 35999.0502909 * T) * RAD;
    const Mp = (134.9633964 + 477198.8675055 * T) * RAD;
    const F = (93.2720950 + 483202.0175233 * T) * RAD;
    const A1 = (119.75 + 131.849 * T) * RAD, A2 = (53.09 + 479264.290 * T) * RAD;
    const A3 = (313.45 + 481266.484 * T) * RAD;
    const E = 1 - 0.002516 * T - 0.0000074 * T * T;
    let sl = 0, sb = 0;
    for (const [d, m, mp, f, c] of LONT)
      sl += c * Math.pow(E, Math.abs(m)) * Math.sin(d * D + m * M + mp * Mp + f * F);
    for (const [d, m, mp, f, c] of LATT)
      sb += c * Math.pow(E, Math.abs(m)) * Math.sin(d * D + m * M + mp * Mp + f * F);
    const Lr = Lp * RAD;
    sl += 3958 * Math.sin(A1) + 1962 * Math.sin(Lr - F) + 318 * Math.sin(A2);
    sb += -2235 * Math.sin(Lr) + 382 * Math.sin(A3) + 175 * Math.sin(A1 - F) +
          175 * Math.sin(A1 + F) + 127 * Math.sin(Lr - Mp) - 115 * Math.sin(Lr + Mp);
    return [(((Lp + sl / 1e6) % 360) + 360) % 360, sb / 1e6];
  }
  function eclToEq(lam, beta, jd) {
    const T = (jd - 2451545.0) / 36525.0;
    const eps = (23.439291 - 0.0130042 * T) * RAD;
    lam *= RAD; beta *= RAD;
    const ra = Math.atan2(Math.sin(lam) * Math.cos(eps) - Math.tan(beta) * Math.sin(eps), Math.cos(lam));
    const dec = Math.asin(Math.sin(beta) * Math.cos(eps) + Math.cos(beta) * Math.sin(eps) * Math.sin(lam));
    return [ra, dec];
  }
  function altitude(ra, dec, jd) {
    const gmst = 280.46061837 + 360.98564736629 * (jd - 2451545.0);
    const ha = (gmst + LON) * RAD - ra, lat = LAT * RAD;
    return Math.asin(Math.sin(lat) * Math.sin(dec) + Math.cos(lat) * Math.cos(dec) * Math.cos(ha)) / RAD;
  }
  function sunAlt(jd) {
    const n = jd - 2451545.0;
    const L = 280.460 + 0.9856474 * n, g = (357.528 + 0.9856003 * n) * RAD;
    const lam = (((L + 1.915 * Math.sin(g) + 0.020 * Math.sin(2 * g)) % 360) + 360) % 360;
    const [ra, dec] = eclToEq(lam, 0, jd);
    return altitude(ra, dec, jd);
  }
  function moonAlt(jd) {
    const [lam, beta] = moonEcliptic(jd);
    const [ra, dec] = eclToEq(lam, beta, jd);
    return altitude(ra, dec, jd);
  }
  const jdOf = ms => ms / 86400000 + 2440587.5;

  function runs(mask) {
    const out = []; let start = -1;
    for (let i = 0; i < mask.length; i++) {
      if (mask[i] && start < 0) start = i;
      else if (!mask[i] && start >= 0) { out.push([start, i]); start = -1; }
    }
    if (start >= 0) out.push([start, mask.length]);
    return out;
  }

  const cache = {};
  /* The evening of y-m-d, from 3 pm until 10 am the next morning. Times are UTC milliseconds.
     night: [dusk, dawn] (sun below -6 degrees) or null; dark: moon-free stretches of night;
     moonUp: stretches with the moon above the horizon; darkHours; moonRise; moonSet. */
  function nightSky(y, m, d) {
    const key = y + '-' + m + '-' + d;
    if (cache[key]) return cache[key];
    const start = dallasToUtc(y, m, d, 15, 0), N = 19 * 60;
    const isNight = new Array(N), moonAbove = new Array(N);
    for (let i = 0; i < N; i++) {
      const jd = jdOf(start + i * 60000);
      isNight[i] = sunAlt(jd) < DARK_SUN;
      moonAbove[i] = moonAlt(jd) > MOON_H0;
    }
    const at = i => start + i * 60000;
    const span = r => [at(r[0]), at(r[1])];
    const darkMask = isNight.map((v, i) => v && !moonAbove[i]);
    const nights = runs(isNight).map(span);
    const dark = runs(darkMask).map(span);
    let rise = null, set = null;
    for (let i = 1; i < N; i++) {
      if (moonAbove[i] && !moonAbove[i - 1] && rise === null) rise = at(i);
      if (!moonAbove[i] && moonAbove[i - 1] && set === null) set = at(i);
    }
    const darkHours = dark.reduce((s, r) => s + (r[1] - r[0]), 0) / 3600000;
    const res = {night: nights.length ? [nights[0][0], nights[nights.length - 1][1]] : null,
      moonUp: runs(moonAbove).map(span), dark: dark, darkHours: darkHours,
      moonRise: rise, moonSet: set};
    cache[key] = res;
    return res;
  }

  root.Sky = {chiParts, dallasToUtc, timeText, hourText, hourKey, nightSky, moonEcliptic, moonAlt, sunAlt, jdOf};
})(typeof window !== 'undefined' ? window : globalThis);
