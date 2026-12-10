/* Moon phase and the little moon drawing. A port of nightlib/moon.py. */
(function (root) {
  'use strict';
  const SYNODIC = 29.530588853;
  const REF = Date.UTC(2000, 0, 6, 18, 14);

  // 0 = new moon, 0.5 = full moon, for the evening (9 pm) of a date
  function phase(y, m, d) {
    const days = (Date.UTC(y, m - 1, d, 21, 0) - REF) / 86400000;
    return (((days % SYNODIC) + SYNODIC) % SYNODIC) / SYNODIC;
  }
  const illum = p => (1 - Math.cos(2 * Math.PI * p)) / 2;
  function phaseName(p) {
    if (p < 0.03 || p > 0.97) return 'New moon';
    if (p < 0.22) return 'Waxing crescent';
    if (p < 0.28) return 'First quarter';
    if (p < 0.47) return 'Waxing gibbous';
    if (p < 0.53) return 'Full moon';
    if (p < 0.72) return 'Waning gibbous';
    if (p < 0.78) return 'Last quarter';
    return 'Waning crescent';
  }
  function svg(p, glow, size) {
    size = size || 46;
    const r = 20, cx = 24, cy = 24, k = illum(p);
    const rx = r * Math.abs(1 - 2 * k), sweep = k > 0.5 ? 1 : 0;
    const path = 'M' + cx + ',' + (cy - r) + ' A' + r + ',' + r + ' 0 0 1 ' + cx + ',' + (cy + r) +
      ' A' + rx.toFixed(2) + ',' + r + ' 0 0 ' + sweep + ' ' + cx + ',' + (cy - r) + ' Z';
    const flip = p < 0.5 ? '' : ' transform="translate(48,0) scale(-1,1)"';
    const px = 4 + 12 * glow, alpha = 0.25 + 0.6 * glow;
    return '<svg viewBox="0 0 48 48" width="' + size + '" height="' + size + '" ' +
      'style="filter:drop-shadow(0 0 ' + Math.round(px) + 'px rgba(255,214,140,' + alpha.toFixed(2) + '))" aria-hidden="true">' +
      '<circle cx="24" cy="24" r="20" fill="#1a2240" stroke="rgba(255,214,140,0.22)"/>' +
      '<path d="' + path + '" fill="#f3e3b8"' + flip + '/></svg>';
  }
  root.Moon = {SYNODIC, phase, illum, phaseName, svg};
})(typeof window !== 'undefined' ? window : globalThis);
