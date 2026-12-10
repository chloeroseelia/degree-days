/* The moth forecast model. It uses the five numbers that change when you move away from
   the baseline day, which is a dry day in the same month with normal temperature and
   cloud cover and a half moon. Everything else (the month, the year) cancels out. */
(function (root) {
  'use strict';
  let M = null;

  function load(model) { M = model; }

  function change(month, tempAnomC, rainy, cloudAnom, moon) {
    const cool = M.cool_months.indexOf(month) >= 0 ? 1 : 0;
    const x = [tempAnomC, tempAnomC * cool, rainy ? 1 : 0, cloudAnom, moon - 0.5];
    let d = 0, v = 0;
    for (let i = 0; i < 5; i++) {
      d += M.coefs[i] * x[i];
      for (let j = 0; j < 5; j++) v += x[i] * M.cov[i][j] * x[j];
    }
    const se = Math.sqrt(Math.max(v, 0));
    return {change: Math.exp(d) - 1, lo: Math.exp(d - M.z * se) - 1, hi: Math.exp(d + M.z * se) - 1};
  }

  // The same sum, split by factor. On the log scale the parts add, so each factor's own effect
  // is exp(part) - 1 and the four (1 + effect) values multiply to 1 + change.
  function parts(month, tempAnomC, rainy, cloudAnom, moon) {
    const cool = M.cool_months.indexOf(month) >= 0 ? 1 : 0, c = M.coefs;
    const raw = [
      {key: 'temp', part: c[0] * tempAnomC + c[1] * tempAnomC * cool},
      {key: 'rain', part: c[2] * (rainy ? 1 : 0)},
      {key: 'cloud', part: c[3] * cloudAnom},
      {key: 'moon', part: c[4] * (moon - 0.5)}];
    return raw.map(p => Object.assign(p, {effect: Math.exp(p.part) - 1}));
  }

  const isCool = month => M.cool_months.indexOf(month) >= 0;
  const normals = month => M.normals[String(month)];
  const shiftFor = (month, tempAnomC) =>
    isCool(month) ? Math.max(-1, Math.min(1, M.shift_per_c * tempAnomC)) : 0;

  root.Model = {load, change, parts, isCool, normals, shiftFor,
                get months() { return M.months; }, get tests() { return M.tests; }};
})(typeof window !== 'undefined' ? window : globalThis);
