/* Moth Night Forecast: the page. It loads the exported model and moth data, asks Open-Meteo
   for the forecast, and draws everything. No libraries. */
(function () {
  'use strict';
  const $ = s => document.querySelector(s);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const FULL_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
                       'October', 'November', 'December'];
  const z2 = n => String(n).padStart(2, '0');

  // ---------------------------------------------------------------- dates as 'YYYY-MM-DD'
  const iso = (y, m, d) => y + '-' + z2(m) + '-' + z2(d);
  const parse = s => { const p = s.split('-'); return {y: +p[0], m: +p[1], d: +p[2]}; };
  function addDays(s, n) {
    const p = parse(s), t = new Date(Date.UTC(p.y, p.m - 1, p.d + n));
    return iso(t.getUTCFullYear(), t.getUTCMonth() + 1, t.getUTCDate());
  }
  const weekday = s => { const p = parse(s); return new Date(Date.UTC(p.y, p.m - 1, p.d)).getUTCDay(); };
  const dayName = s => DAYS[weekday(s)];
  const mdText = s => { const p = parse(s); return MONTHS[p.m - 1] + ' ' + p.d; };
  const longText = s => dayName(s) + ' ' + mdText(s);
  const nowParts = Sky.chiParts(Date.now());
  const TODAY = iso(nowParts.y, nowParts.m, nowParts.d);

  const pct = v => (v >= 0 ? '+' : '−') + Math.abs(Math.round(v * 100)) + '%';
  const num = v => (v >= 0 ? '+' : '−') + Math.abs(Math.round(v * 100));

  // One set of verdict levels, used everywhere a night gets a label. They go by the rounded
  // percent the page shows, so a night shown as +10% is always Good.
  function verdict(c) {
    const r = Math.round(c * 100);
    if (r >= 25) return {key: 'standout', word: '✦ Standout'};
    if (r >= 10) return {key: 'good', word: '✧ Good'};
    if (r >= -10) return {key: 'typical', word: 'Typical'};
    return {key: 'quiet', word: 'Quiet'};
  }
  const STANDOUT_TIP = 'Worth setting up a light and a white sheet.';
  const toF = c => c * 9 / 5 + 32;
  const chartW = el => clamp(el.clientWidth || ($('#page').clientWidth - 44), 300, 640);

  // ---------------------------------------------------------------- state
  const S = {date: TODAY, view: 'week', pm: 0, more: false, adjKey: '', fid: 0, adjusted: false, info: false};
  let species = [], guide = {}, fcDays = null, fcFailed = false, hourly = {};
  let cur = null;  // the numbers for the selected night

  const selDate = () => S.date;

  // the calendar covers this month and the next two, from today on
  function calMonths() {
    const out = [];
    for (let k = 0; k < 3; k++) {
      const i = nowParts.m - 1 + k;
      out.push({y: nowParts.y + Math.floor(i / 12), m: i % 12 + 1});
    }
    return out;
  }
  function lastCalDay() {
    const mo = calMonths()[2];
    return iso(mo.y, mo.m, new Date(Date.UTC(mo.y, mo.m, 0)).getUTCDate());
  }
  const inRange = d => /^\d{4}-\d{2}-\d{2}$/.test(d) && d >= TODAY && d <= lastCalDay() && !isNaN(Date.parse(d));
  function dateFromHash() {
    const m = location.hash.match(/night=(\d{4}-\d{2}-\d{2})/);
    return m && inRange(m[1]) ? m[1] : TODAY;
  }
  // an outlook: a night past the forecast, so only the moon is known (unless the user has adjusted conditions)
  const isOutlook = () => !cur.fc && (fcDays !== null) && !S.adjusted;

  // ---------------------------------------------------------------- forecast
  async function fetchForecast() {
    const base = {latitude: 32.8, longitude: -97.0, timezone: 'America/Chicago', forecast_days: 8,
                  hourly: 'temperature_2m'};
    const baseVars = ['temperature_2m_mean', 'temperature_2m_max', 'temperature_2m_min', 'precipitation_sum'];
    let data = null;
    for (const extra of [['cloud_cover_mean'], []]) {
      const q = new URLSearchParams(Object.assign({}, base, {daily: baseVars.concat(extra).join(',')}));
      const r = await fetch('https://api.open-meteo.com/v1/forecast?' + q);
      if (r.ok) { data = await r.json(); break; }
    }
    if (!data) throw new Error('forecast unavailable');
    const d = data.daily, days = [];
    const val = (k, i) => (d[k] && d[k][i] !== null && d[k][i] !== undefined) ? d[k][i] : null;
    d.time.forEach((ds, i) => {
      let t = val('temperature_2m_mean', i);
      if (t === null) {
        const hi = val('temperature_2m_max', i), lo = val('temperature_2m_min', i);
        if (hi !== null && lo !== null) t = (hi + lo) / 2;
      }
      if (t === null) return;
      days.push({date: ds, tempC: t, cloud: val('cloud_cover_mean', i), precip: val('precipitation_sum', i)});
    });
    const h = {};
    if (data.hourly) data.hourly.time.forEach((t, i) => {
      if (data.hourly.temperature_2m[i] !== null) h[t] = toF(data.hourly.temperature_2m[i]);
    });
    return {days: days.slice(0, 7), hourly: h};
  }

  const fcFor = date => (fcDays || []).find(x => x.date === date) || null;

  // a forecast night's numbers, from the same rounded inputs the card starts with, so the two always agree
  function nightStat(day) {
    const p = parse(day.date), n = Model.normals(p.m), d = defaults(day.date);
    const ph = Moon.phase(p.y, p.m, p.d), moon = d.moon / 100;
    const rainy = d.rain, tAnom = (d.temp - toF(n.temp_c)) / 1.8, cloudAnom = d.cloud - n.cloud;
    const c = Model.change(p.m, tAnom, rainy, cloudAnom, moon);
    const parts = Model.parts(p.m, tAnom, rainy, cloudAnom, moon);
    return Object.assign({}, day, {rainy, ph, chg: c.change, reason: shortReason(parts, tAnom, cloudAnom, moon)});
  }

  // the one or two biggest factors in a word or two: "warm, clear"
  function shortReason(parts, tAnom, cloudAnom, moon) {
    const word = x => {
      if (x.key === 'temp') return tAnom > 0 ? 'warm' : Math.abs(x.effect) >= 0.10 ? 'cold' : 'cool';
      if (x.key === 'cloud') return cloudAnom < 0 ? 'clear' : 'cloudy';
      if (x.key === 'rain') return 'rain';
      return x.effect > 0 ? (moon <= 0.1 ? 'new moon' : 'dark sky') : 'bright moon';
    };
    const big = parts.filter(x => Math.round(x.effect * 100) !== 0)
      .sort((a, b) => Math.abs(b.effect) - Math.abs(a.effect)).slice(0, 2);
    return big.length ? big.map(word).join(', ') : 'near normal';
  }

  // ---------------------------------------------------------------- the numbers for one night
  function defaults(date) {
    const p = parse(date), n = Model.normals(p.m), fc = fcFor(date), normalF = toF(n.temp_c);
    return {
      temp: clamp(Math.round(fc ? toF(fc.tempC) : normalF), -5, 112),
      cloud: clamp(Math.round(fc && fc.cloud !== null ? fc.cloud : n.cloud), 0, 100),
      moon: Math.round(Moon.illum(Moon.phase(p.y, p.m, p.d)) * 100 / 5) * 5,
      rain: !!(fc && (fc.precip || 0) >= 1)};
  }
  function syncSliders(date) {
    const d = defaults(date);
    $('#temp').value = d.temp; $('#cloud').value = d.cloud; $('#moon').value = d.moon;
    $('#rain').checked = d.rain;
  }

  function compute() {
    const date = selDate(), p = parse(date), n = Model.normals(p.m);
    const key = date + '|' + S.fid + '|' + (fcDays ? 'f' : 'n');
    if (key !== S.adjKey) { S.adjKey = key; S.adjusted = false; syncSliders(date); }
    const tempF = +$('#temp').value, cloud = +$('#cloud').value, moon = +$('#moon').value / 100;
    const rainy = $('#rain').checked, normalF = toF(n.temp_c), tAnom = (tempF - normalF) / 1.8;
    const r = Model.change(p.m, tAnom, rainy, cloud - n.cloud, moon);
    cur = {date, p, month: p.m, n, tempF, cloud, moon, rainy, normalF, tAnom, r,
           ph: Moon.phase(p.y, p.m, p.d), fc: fcFor(date)};
    cur.moonOnly = Model.parts(p.m, 0, false, 0, moon).find(x => x.key === 'moon').effect;
    cur.shown = isOutlook() ? cur.moonOnly : r.change;   // the number the page shows and the mood follows
  }

  // ---------------------------------------------------------------- the top panel
  function renderCard() {
    const {date, p, r, ph} = cur, glow = clamp(0.2 + 0.6 * r.change, 0.05, 1);
    const title = (date === TODAY ? 'Tonight · ' : '') + longText(date), outlook = isOutlook();
    const darkH = Sky.nightSky(p.y, p.m, p.d).darkHours;
    const sub = Moon.phaseName(ph) + ' · ' + Math.round(Moon.illum(ph) * 100) + '% lit' +
      (outlook ? ' · ' + darkText(darkH, 'hrs') : '');
    const nDays = Math.round((((0.5 - ph) % 1) + 1) % 1 * Moon.SYNODIC);
    let sub2;
    if (date === TODAY) sub2 = nDays === 0 ? 'Full moon tonight' : 'Full moon in ' + nDays + ' day' + (nDays !== 1 ? 's' : '');
    else sub2 = nDays ? 'Next full moon: ' + mdText(addDays(date, nDays)) : 'Full moon';
    const v = verdict(r.change), standout = v.key === 'standout' && !outlook;
    let answer, extra = standout ? '<div class="dc-tip">' + STANDOUT_TIP + '</div>' : '';
    if (outlook) {
      answer = '<div class="dc-answer" aria-live="polite"><div class="dc-verdict">Moon only</div>' +
        '<div class="dc-pct">' + pct(cur.moonOnly) + ' <span class="dc-range">· no weather yet</span></div></div>';
      const lead = darkH >= 9 ? 'This is one of the darkest nights of the month, a good one to plan around.'
        : darkH >= 4 ? 'Moonlight for part of the night.' : 'Bright moonlight most of the night.';
      extra = '<div class="dc-outlook">Outlook, not a forecast. The weather for this night isn\'t known yet, so only the moon counts. ' +
        lead + ' Check back within a week of the date. To try a what-if, open Adjust conditions: they start at normal for the date.</div>';
    } else {
      answer = '<div class="dc-answer" aria-live="polite"><div class="dc-verdict">' + v.word + '</div>' +
        '<div class="dc-pct">' + pct(r.change) + ' <span class="dc-range" title="95% range">· ' + num(r.lo) + ' to ' + num(r.hi) +
        '</span></div></div>';
    }
    $('#inputs').classList.toggle('standout', standout);
    $('#card').innerHTML = '<div class="dcard"><div class="dc-head"><div class="dc-moon">' + Moon.svg(ph, glow, 72) + '</div><div class="dc-text">' +
      '<div class="dc-date">' + title + '</div><div class="dc-sub">' + sub + '</div>' +
      (Moon.phaseName(ph) === 'Full moon' ? '' : '<div class="dc-sub2">' + sub2 + '</div>') + '</div></div>' + answer + '</div>' +
      extra + nightPanel(p, date);
  }

  const hourlyKeyAt = ms => Sky.hourKey(ms);

  function nightPanel(p, date) {
    const sky = Sky.nightSky(p.y, p.m, p.d);
    if (!sky.night) return '';
    const [dusk, dawn] = sky.night, start = Sky.dallasToUtc(p.y, p.m, p.d, 18, 0);
    const inside = (spans, t) => spans.some(s => s[0] <= t && t < s[1]);
    let dots = '';
    for (let i = 0; i < 13; i++) {
      const t = start + i * 3600000, mid = t + 1800000, dark = inside(sky.dark, mid);
      const state = dark ? 'dark, moon down' : (mid < dusk || mid >= dawn ? 'twilight' : 'moon up');
      const tf = hourly[hourlyKeyAt(t)];
      const tip = Sky.hourText(t) + ' · ' + state + (tf !== undefined ? ' · ' + Math.round(tf) + '°F' : '');
      const glow = dark ? '<circle cx="11" cy="11" r="8" fill="#ffd68c" opacity="0.3"/>' : '';
      dots += '<span class="nt-dot" tabindex="0" data-tip="' + tip + '" aria-label="' + tip + '">' +
        '<svg width="22" height="22" viewBox="0 0 22 22">' + glow + '<circle cx="11" cy="11" r="3.5" fill="' +
        (dark ? '#ffd68c' : '#6d7298') + '"/></svg></span>';
    }
    let fromV, fromS, forV, forS;
    if (sky.dark.length) {
      const longest = sky.dark.reduce((a, b) => (b[1] - b[0] > a[1] - a[0] ? b : a));
      fromV = Sky.timeText(longest[0]); fromS = 'to ' + Sky.timeText(longest[1]);
      forV = sky.darkHours.toFixed(1) + ' hrs'; forS = 'no moon in the sky';
    } else { fromV = 'None'; fromS = 'moon up all night'; forV = '0 hrs'; forS = 'no fully dark hours'; }
    let bestV = 'n/a', bestS = 'no hourly forecast';
    const best = bestStretch(date, sky);
    if (best) { bestV = Sky.hourText(best.mid[0]); bestS = 'about ' + Math.round(best.mid[1]) + '°F'; }
    const tile = (k, v, s) => '<div class="nt-tile"><div class="nt-k">' + k + '</div><div class="nt-v">' + v +
      '</div><div class="nt-s">' + s + '</div></div>';
    return '<div class="nt"><div class="nt-dots">' + dots + '</div><div class="nt-axis"><span>6 pm</span>' +
      '<span>midnight</span><span>6 am</span></div><div class="nt-tiles">' + tile('Dark from', fromV, fromS) +
      tile('Dark for', forV, forS) + tile('Best hour', bestV, bestS) + '</div></div>';
  }

  // the warmest three hours after dusk; "mid" is the middle hour
  function nightHours(sky, p) {
    const [dusk, dawn] = sky.night, out = [];
    const t0 = Sky.dallasToUtc(p.y, p.m, p.d, 15, 0);
    for (let t = t0; t <= dawn + 3600000; t += 3600000) {
      const v = hourly[hourlyKeyAt(t)];
      if (v !== undefined) out.push([t, v]);
    }
    return out;
  }
  function bestStretch(date, sky) {
    const p = parse(date), [dusk, dawn] = sky.night;
    const after = nightHours(sky, p).filter(x => x[0] >= dusk && x[0] <= dawn);
    if (after.length < 3) return null;
    let bi = -1, bm = -1e9;
    for (let i = 0; i + 3 <= after.length; i++) {
      const m = (after[i][1] + after[i + 1][1] + after[i + 2][1]) / 3;
      if (m > bm) { bm = m; bi = i; }
    }
    return {i: bi, mean: bm, after, mid: after[bi + 1]};
  }

  // ---------------------------------------------------------------- pick a night: the week list and the calendar
  const VCLASS = {quiet: 'v-quiet', typical: 'v-typical', good: 'v-good', standout: 'v-standout'};
  const dayLabel = d => (d === TODAY ? 'Tonight' : dayName(d));
  // "about 12 hrs of full dark", or "no full dark" when it rounds to nothing
  function darkText(h, unit) {
    const n = Math.round(h);
    if (n === 0) return 'no full dark';
    return 'about ' + n + ' ' + (unit === 'hrs' ? 'hr' + (n === 1 ? '' : 's') : 'hour' + (n === 1 ? '' : 's')) + ' of full dark';
  }

  function renderPick() {
    const stats = (fcDays || []).map(nightStat);
    // the hint on the drawer's header line when it is closed
    const best = stats.slice().sort((a, b) => b.chg - a.chg)[0];
    $('#pickhint').textContent = best && ['good', 'standout'].includes(verdict(best.chg).key) ? 'This week: ' + (best.date === TODAY ? 'tonight' : dayName(best.date)) + ' looks best' : '';
    if (S.view === 'week') renderWeek(stats); else renderCal(stats);
  }

  function renderWeek(stats) {
    let h;
    if (!fcDays) h = '<p class="note">Loading the forecast…</p>';
    else if (!stats.length) h = '<p class="note">Couldn\'t reach the forecast service. You can still look ahead with the calendar.</p>';
    else h = '<div class="wk" role="group" aria-label="The next seven nights">' + stats.map(x => {
      const v = verdict(x.chg), on = x.date === S.date;
      const label = dayLabel(x.date) + ', ' + mdText(x.date) + ': ' + v.word.replace(/[✦✧] /, '') + ', ' + pct(x.chg) + ', ' + x.reason;
      return '<button type="button" class="wk-row ' + VCLASS[v.key] + (on ? ' on' : '') + '" data-date="' + x.date + '" aria-pressed="' + on +
        '" aria-label="' + esc(label) + '"><span class="wk-day">' + dayLabel(x.date) + '</span>' +
        '<span class="wk-moon">' + Moon.svg(x.ph, 0, 13) + '</span>' +
        '<span class="wk-info">' + mdText(x.date) + ' <span class="wk-reason">· ' + x.reason + '</span></span>' +
        '<span class="wk-verdict">' + v.word + '</span><span class="wk-pct">' + pct(x.chg) + '</span></button>';
    }).join('') + '</div>';
    const last = stats.length ? stats[stats.length - 1].date : null;
    h += '<p class="wk-more">' + (last ? 'Later than ' + mdText(last) + '? ' : '') +
      '<button type="button" class="linkish" id="opencal">Open calendar ›</button></p>';
    $('#pickbody').innerHTML = h;
  }

  function renderCal(stats) {
    const months = calMonths(), mo = months[S.pm];
    const byDate = {}; stats.forEach(x => { byDate[x.date] = x; });
    let h = '<div class="cal-top"><div class="pills">' + months.map((x, k) =>
      '<button type="button" class="pill' + (S.pm === k ? ' on' : '') + '" data-pm="' + k + '">' + MONTHS[x.m - 1] + ' ' + x.y + '</button>').join('') +
      '</div><button type="button" class="linkish" id="backweek">‹ Back to this week</button></div>';
    h += '<div class="cal" role="group" aria-label="' + FULL_MONTHS[mo.m - 1] + ' ' + mo.y + '">' +
      DAYS.map(d => '<span class="cal-wd" aria-hidden="true">' + d + '</span>').join('');
    const firstDow = new Date(Date.UTC(mo.y, mo.m - 1, 1)).getUTCDay(), last = new Date(Date.UTC(mo.y, mo.m, 0)).getUTCDate();
    for (let i = 0; i < firstDow; i++) h += '<span class="cal-blank"></span>';
    for (let d = 1; d <= last; d++) {
      const key = iso(mo.y, mo.m, d), ph = Moon.phase(mo.y, mo.m, d), past = key < TODAY, fc = byDate[key];
      let line, tip, cls = 'cal-day';
      if (fc) {
        const v = verdict(fc.chg);
        line = '<span class="cal-line ' + VCLASS[v.key] + '">' + pct(fc.chg) + '</span>';
        tip = mdText(key) + ' · ' + v.word.replace(/[✦✧] /, '') + ', ' + pct(fc.chg) + ' vs. a typical night';
        cls += ' fc';
      } else {
        const dh = Sky.nightSky(mo.y, mo.m, d).darkHours, hr = Math.round(dh);
        line = '<span class="cal-line ' + (dh >= 9 ? 'dk-hi' : dh >= 4 ? 'dk-mid' : 'dk-lo') + '">' + hr + 'h<span class="cal-unit"> dark</span></span>';
        tip = mdText(key) + ' · ' + Moon.phaseName(ph).toLowerCase() + ' · ' + darkText(dh, 'hours');
      }
      if (past) cls += ' past';
      if (key === S.date) cls += ' on';
      h += '<button type="button" class="' + cls + '" data-date="' + key + '"' + (past ? ' disabled' : '') +
        ' title="' + esc(tip) + '" aria-label="' + esc(tip) + '"' + (key === S.date ? ' aria-pressed="true"' : '') + '>' +
        '<span class="cal-num">' + d + '</span>' + Moon.svg(ph, 0, 14) + line + '</button>';
    }
    h += '</div><p class="cal-help">How to read this <button type="button" class="info-btn" id="calinfo" aria-expanded="' + S.info +
      '" aria-controls="calinfobox" aria-label="How to read this calendar">i</button></p>' +
      '<div class="cal-infobox" id="calinfobox"' + (S.info ? '' : ' hidden') + '>Outlined days have a weather forecast: the number is how that ' +
      'night compares with a typical one. Later days show the hours with no sun or moon up. More is better.</div>';
    $('#pickbody').innerHTML = h;
  }

  // a night inside the forecast opens on the week list; one past it opens on the calendar, at its month
  function viewFor(date) {
    if (!fcDays || fcFor(date) || date === TODAY) { S.view = 'week'; return; }
    S.view = 'cal';
    S.pm = Math.max(calMonths().findIndex(x => date.startsWith(iso(x.y, x.m, 1).slice(0, 8))), 0);
  }

  // choose a night for the whole page
  function selectDate(date, user) {
    if (!inRange(date)) return;
    S.date = date;
    if (history.replaceState) history.replaceState(null, '', '#night=' + date);
    const focusedDate = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.date : null;
    renderAll();
    if (focusedDate) { const el = document.querySelector('#pickbody [data-date="' + focusedDate + '"]'); if (el) el.focus(); }
    if (user) { const c = $('#inputs'); c.classList.remove('flash'); void c.offsetWidth; c.classList.add('flash'); }
  }

  function renderNote() {
    const fc = cur.fc, el = $('#fcnote');
    if (fc) {
      const bits = [Math.round(toF(fc.tempC)) + '°F average'];
      if (fc.cloud !== null) bits.push(Math.round(fc.cloud) + '% cloud');
      bits.push((fc.precip || 0) >= 1 ? 'rain' : 'no rain');
      el.textContent = 'Using the forecast for ' + mdText(cur.date) + ': ' + bits.join(', ') + '.';
    } else if (fcFailed) el.textContent = "Couldn't reach the forecast service, so conditions start at normal.";
    else if (!fcDays) el.textContent = 'Loading the forecast…';
    else el.textContent = S.adjusted ? 'No forecast reaches this night yet, so these are your what-if conditions.' : '';
    el.hidden = !el.textContent;
    $('#reset').hidden = !fc && !S.adjusted;
    $('#reset').textContent = fc ? 'Reset to forecast' : 'Reset to normal';
    $('#tlabel').textContent = 'Average temperature (°F). Normal is ' + Math.round(cur.normalF) + '°F';
    $('#clabel').textContent = 'Cloud cover (%). Normal is ' + Math.round(cur.n.cloud) + '%';
    $('#tval').textContent = cur.tempF + '°F'; $('#cval').textContent = cur.cloud + '%';
    $('#mval').textContent = Math.round(cur.moon * 100) + '%';
  }

  // ---------------------------------------------------------------- forecast tab
  // what's driving the forecast: a plain sentence, one chip per factor, and the total
  function driverChip(x) {
    const monthName = FULL_MONTHS[cur.month - 1], r = Math.round(x.effect * 100), shown = r === 0 ? '0%' : pct(x.effect);
    let label, detail;
    if (x.key === 'temp') {
      const dF = Math.round(cur.tempF - cur.normalF);
      label = dF === 0 ? 'Normal temp' : Math.abs(dF) + '°F ' + (dF > 0 ? 'warmer' : 'colder');
      detail = (dF === 0 ? 'Normal temperature for ' + monthName : Math.abs(dF) + '°F ' + (dF > 0 ? 'warmer' : 'colder') +
        ' than normal for ' + monthName) + ': ' + cur.tempF + '°F vs ' + Math.round(cur.normalF) + '°F normal' +
        (Model.isCool(cur.month) ? '' : ' (temperature barely matters this time of year)');
    } else if (x.key === 'cloud') {
      const now = Math.round(cur.cloud), usual = Math.round(cur.n.cloud);
      label = r === 0 ? 'Usual cloud' : now < usual ? 'Clear sky' : 'Cloudy';
      detail = (now < usual ? 'Clearer than usual' : now > usual ? 'Cloudier than usual' : 'Usual cloud cover') +
        ': ' + now + '% cloud vs ' + usual + '% normal';
    } else if (x.key === 'moon') {
      const lit = Math.round(cur.moon * 100);
      label = lit === 0 ? 'New moon' : lit === 100 ? 'Full moon' : 'Moon ' + lit + '% lit';
      detail = label + ', compared with a half moon';
    } else {
      label = cur.rainy ? 'Rain' : 'No rain';
      detail = cur.rainy ? 'Rain expected (1 mm or more)' : 'No rain expected';
    }
    detail += ', ' + shown;
    const sign = r === 0 ? 'zero' : x.effect > 0 ? 'up' : 'down';
    const w = r === 0 ? 0 : clamp(Math.abs(x.effect) / 0.15 * 40, 6, 40);
    return '<span class="dchip ' + sign + '" title="' + esc(detail) + '" aria-label="' + esc(detail) + '" role="listitem">' +
      '<span class="dchip-label">' + label + '</span>' + (w ? '<span class="dchip-bar" style="width:' + w.toFixed(0) + 'px"></span>' : '') +
      '<span class="dchip-pct">' + shown + '</span></span>';
  }

  // on an outlook night only the moon is known, so the weather chips carry no value
  function unknownChip(x) {
    const label = {temp: 'Temperature', cloud: 'Cloud', rain: 'Rain'}[x.key];
    const detail = label + ': no forecast for this night yet';
    return '<span class="dchip zero" title="' + detail + '" aria-label="' + detail + '" role="listitem">' +
      '<span class="dchip-label">' + label + '</span><span class="dchip-pct">—</span></span>';
  }

  function renderResult() {
    const {p, tAnom, rainy, cloud, n, moon} = cur, monthName = FULL_MONTHS[cur.month - 1];
    const parts = Model.parts(p.m, tAnom, rainy, cloud - n.cloud, moon)
      .sort((a, b) => Math.abs(b.effect) - Math.abs(a.effect));
    const outlook = isOutlook();
    const said = outlook ? Explain.outlook({parts, moon})
      : Explain.sentence({parts, tempAnom: tAnom, cloudAnom: cloud - n.cloud, moon,
        cool: Model.isCool(cur.month), monthName, tonight: cur.date === TODAY});
    const t = cur.shown, tr = Math.round(t * 100);
    $('#result').innerHTML = '<div class="panel drivers"><h3>What\'s driving it</h3>' +
      '<p class="dr-say">' + said + '</p>' +
      '<div class="dchips" role="list">' + (outlook ? parts.slice().sort((a, b) => (b.key === 'moon') - (a.key === 'moon')) : parts).map(x => (outlook && x.key !== 'moon' ? unknownChip(x) : driverChip(x))).join('') + '</div>' +
      '<div class="dr-total"><span>Total</span><span class="dr-total-pct ' + (tr > 0 ? 'up' : tr < 0 ? 'down' : 'zero') +
      '" title="The factors multiply rather than add, so they may not sum exactly.">' + (tr === 0 ? '0%' : pct(t)) + '</span></div>' +
      '<p class="note">Compared with a dry, half-moon night at ' + monthName + '\'s usual temperature and cloud. ' +
      'Single nights vary more.</p></div>';
  }

  function renderHours() {
    const {p, date} = cur, sky = Sky.nightSky(p.y, p.m, p.d);
    $('#hourhead').textContent = 'Hour by hour, ' + mdText(date);
    const box = $('#hours'), note = $('#hournote');
    if (!sky.night) { box.innerHTML = ''; note.textContent = ''; return; }
    const [dusk, dawn] = sky.night;
    const pts = nightHours(sky, p).filter(x => x[0] >= dusk - 3600000 && x[0] <= dawn + 3600000);
    if (pts.length < 4) {
      box.innerHTML = '';
      note.textContent = hourly && Object.keys(hourly).length ? "The hourly forecast doesn't reach that night yet." : '';
      return;
    }
    const W = chartW(box), H = 220, L = 38, R = 12, T = 12, B = 26;
    const lblStep = Math.max(1, Math.ceil(pts.length / Math.floor((W - L - R) / 58)));
    const t0 = pts[0][0], t1 = pts[pts.length - 1][0];
    let lo = Math.min(...pts.map(x => x[1])) - 3, hi = Math.max(...pts.map(x => x[1])) + 3;
    const X = t => L + (t - t0) / (t1 - t0) * (W - L - R), Y = v => T + (hi - v) / (hi - lo) * (H - T - B);
    let g = '', defs = '';
    const stop = (o, col, op) => '<stop offset="' + o + '" stop-color="' + col + '" stop-opacity="' + op + '"/>';
    // moon-free dark: a deep indigo wash. An edge fades in over ~8% of the width only where the
    // dark actually starts or ends inside the chart, so a window that runs off the chart stays solid there.
    const INDIGO = '#12155a', DARK_OP = 0.6;
    sky.dark.forEach((s, k) => {
      const a = Math.max(X(Math.max(s[0], t0)), L), b = Math.min(X(Math.min(s[1], t1)), W - R);
      if (b <= a) return;
      const fadeIn = s[0] > t0, fadeOut = s[1] < t1;
      defs += '<linearGradient id="hc-dark' + k + '" x1="0" x2="1" y1="0" y2="0">' +
        stop(0, INDIGO, fadeIn ? 0 : DARK_OP) + stop(0.08, INDIGO, DARK_OP) +
        stop(0.92, INDIGO, DARK_OP) + stop(1, INDIGO, fadeOut ? 0 : DARK_OP) + '</linearGradient>';
      g += '<rect x="' + a + '" y="' + T + '" width="' + (b - a) + '" height="' + (H - T - B) + '" fill="url(#hc-dark' + k + ')"/>';
    });
    const best = bestStretch(date, sky);
    if (best) {
      // the warmest stretch: a soft gold glow, strongest in the middle and near the line
      const a = X(best.after[best.i][0]), b = X(best.after[best.i + 2][0]), pad = (b - a) * 0.35;
      const ly = clamp((Y(best.mean) - T) / (H - T - B), 0.1, 0.9).toFixed(3);
      defs += '<linearGradient id="hc-warm" x1="0" x2="1" y1="0" y2="0">' + stop(0, '#ffbf66', 0) +
        stop(0.25, '#ffbf66', 0.3) + stop(0.5, '#ffc870', 0.55) + stop(0.75, '#ffbf66', 0.3) + stop(1, '#ffbf66', 0) +
        '</linearGradient><linearGradient id="hc-warm-v" x1="0" x2="0" y1="0" y2="1">' + stop(0, '#fff', 0.2) +
        stop(ly, '#fff', 1) + stop(1, '#fff', 0.2) + '</linearGradient>' +
        '<mask id="hc-warm-m"><rect x="' + (a - pad) + '" y="' + T + '" width="' + (b - a + 2 * pad) + '" height="' + (H - T - B) +
        '" fill="url(#hc-warm-v)"/></mask>';
      g += '<rect x="' + (a - pad) + '" y="' + T + '" width="' + (b - a + 2 * pad) + '" height="' + (H - T - B) +
        '" fill="url(#hc-warm)" mask="url(#hc-warm-m)" style="mix-blend-mode:screen"/>';
    }
    g = '<defs>' + defs + '</defs>' + g;
    for (let k = 0; k <= 4; k++) {
      const v = lo + (hi - lo) * k / 4;
      g += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(v) + '" y2="' + Y(v) + '" stroke="rgba(255,214,140,0.08)"/>' +
        '<text x="' + (L - 6) + '" y="' + (Y(v) + 4) + '" text-anchor="end">' + Math.round(v) + '°</text>';
    }
    g += '<polyline fill="none" stroke="#e6d3a8" stroke-width="2.5" stroke-linejoin="round" points="' +
      pts.map(x => X(x[0]).toFixed(1) + ',' + Y(x[1]).toFixed(1)).join(' ') + '"/>';
    pts.forEach((x, i) => {
      g += '<circle cx="' + X(x[0]).toFixed(1) + '" cy="' + Y(x[1]).toFixed(1) + '" r="3.5" fill="#ffd68c"><title>' +
        Sky.hourText(x[0]) + ' · ' + Math.round(x[1]) + '°F</title></circle>';
      if (i % lblStep === 0) g += '<text x="' + X(x[0]).toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle">' + Sky.hourText(x[0]) + '</text>';
    });
    box.innerHTML = '<svg class="chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Temperature through the night">' + g + '</svg>';
    const hasDark = sky.dark.some(s => s[1] > t0 && s[0] < t1);
    note.textContent = best ? 'Warmest stretch after dark: ' + Sky.hourText(best.after[best.i][0]) + ' to ' +
      Sky.hourText(best.after[best.i + 2][0] + 3600000) + ', around ' + Math.round(best.mean) + '°F. Warmer hours usually mean more moths on the wing. ' +
      (hasDark ? 'The deep indigo is the moon-free dark, and the gold glow is the warmest stretch.' : 'The gold glow is the warmest stretch. The moon is up all night, so there is no moon-free dark.')
      : (hasDark ? 'The deep indigo is the moon-free dark.' : '');
  }

  // ---------------------------------------------------------------- moths tab
  function likelyOut(month, shift, list, n) {
    if (!list.length) return [];
    const pos = (month - 1) + shift, lo = Math.floor(pos), frac = pos - lo;
    const at = (s, m) => s.counts[((m - 1) % 12 + 12) % 12];
    const scored = list.map(s => [s, at(s, (lo % 12 + 12) % 12 + 1) * (1 - frac) + at(s, ((lo + 1) % 12 + 12) % 12 + 1) * frac]);
    scored.sort((a, b) => b[1] - a[1]);
    return scored.slice(0, n).map(([s]) => {
      const mx = Math.max(...s.counts), cur_ = at(s, month), nxt = at(s, month % 12 + 1), prv = at(s, (month - 2 + 12) % 12 + 1);
      let tag;
      if (mx === 0) tag = 'resting';
      else if (cur_ >= 0.8 * mx) tag = 'peaking';
      else if (cur_ < 0.15 * mx) tag = nxt > cur_ * 2 ? 'building' : 'resting';
      else if (nxt > cur_ * 1.3) tag = 'building';
      else if (prv > cur_ * 1.3) tag = 'fading';
      else tag = 'in flight';
      return {s, tag};
    });
  }

  function cardHtml(x, month) {
    const mx = Math.max(...x.s.counts) || 1;
    const bars = x.s.counts.map((v, i) => '<div class="bar' + (i + 1 === month ? ' now' : '') +
      '" style="height:' + (3 + 22 * v / mx).toFixed(0) + 'px"></div>').join('');
    const ini = 'JFMAMJJASOND'.split('').map(c => '<span>' + c + '</span>').join('');
    return '<div><div class="moth-card t-' + x.tag.replace(' ', '-') + '"><div class="moth-name">' + esc(x.s.name) +
      '</div><div class="moth-tag">' + x.tag + '</div><div class="strip">' + bars + '</div><div class="ini">' + ini +
      '</div><button class="small" data-details="' + esc(x.s.sci) + '">Details</button></div></div>';
  }

  function renderMoths() {
    $('#mothhead').textContent = cur.date === TODAY ? 'Likely out tonight' : 'Likely out on ' + mdText(cur.date);
    const q = $('#q').value.trim().toLowerCase(), grp = $('#grp').value;
    let list = species;
    if (grp !== 'All groups') list = list.filter(s => s.group === grp);
    if (q) list = list.filter(s => (s.name + ' ' + s.sci + ' ' + s.group + ' ' + s.family).toLowerCase().includes(q));
    const filtered = !!q || grp !== 'All groups', limit = (filtered || S.more) ? 8 : 4;
    const cards = likelyOut(cur.month, Model.shiftFor(cur.month, cur.tAnom), list, limit);
    $('#nomatch').hidden = cards.length > 0;
    $('#cards').innerHTML = cards.map(x => cardHtml(x, cur.month)).join('');
    const more = $('#more');
    more.hidden = filtered || !cards.length;
    more.textContent = S.more ? 'Show fewer' : 'Show more moths';
  }

  // ---------------------------------------------------------------- the details pop-up
  const LICENSES = {
    'cc0': ['CC0', 'https://creativecommons.org/publicdomain/zero/1.0/'],
    'cc-by': ['CC BY', 'https://creativecommons.org/licenses/by/4.0/'],
    'cc-by-sa': ['CC BY-SA', 'https://creativecommons.org/licenses/by-sa/4.0/'],
    'cc-by-nc': ['CC BY-NC', 'https://creativecommons.org/licenses/by-nc/4.0/'],
    'cc-by-nc-sa': ['CC BY-NC-SA', 'https://creativecommons.org/licenses/by-nc-sa/4.0/'],
    'cc-by-nd': ['CC BY-ND', 'https://creativecommons.org/licenses/by-nd/4.0/'],
    'cc-by-nc-nd': ['CC BY-NC-ND', 'https://creativecommons.org/licenses/by-nc-nd/4.0/']};
  const INAT = 'https://api.inaturalist.org/v1';
  const taxonCache = {}, photoCache = {};
  async function getTaxon(sci) {
    if (sci in taxonCache) return taxonCache[sci];
    let r = await fetch(INAT + '/taxa?q=' + encodeURIComponent(sci) + '&rank=species&per_page=5');
    if (!r.ok) throw new Error('inat');
    const match = (await r.json()).results.find(t => t.name === sci);
    if (!match) return (taxonCache[sci] = null);
    r = await fetch(INAT + '/taxa/' + match.id);
    if (!r.ok) throw new Error('inat');
    return (taxonCache[sci] = (await r.json()).results[0]);
  }
  async function speciesPhoto(sci) {
    if (sci in photoCache) return photoCache[sci];
    const taxon = await getTaxon(sci);
    if (!taxon) return (photoCache[sci] = null);
    const photos = [];
    if (taxon.default_photo) photos.push(taxon.default_photo);
    (taxon.taxon_photos || []).forEach(tp => { if (tp.photo) photos.push(tp.photo); });
    for (const ph of photos) {
      const code = (ph.license_code || '').toLowerCase();
      if (LICENSES[code] && ph.medium_url)
        return (photoCache[sci] = {url: ph.medium_url, attribution: ph.attribution || '', license: code, id: ph.id, taxon: taxon.id});
    }
    return (photoCache[sci] = {url: null, taxon: taxon.id});
  }
  function photoHtml(ph, name) {
    if (ph === null) return 'No photo found for this species.';
    if (!ph.url) return 'No openly licensed photo is available for this species.<br><a href="https://www.inaturalist.org/taxa/' + ph.taxon + '">See it on iNaturalist</a>';
    const L = LICENSES[ph.license];
    return '<img src="' + esc(ph.url) + '" alt="' + esc(name) + '"><div class="credit">' + esc(ph.attribution) +
      ' \u00b7 <a href="' + L[1] + '">' + L[0] + '</a> \u00b7 <a href="https://www.inaturalist.org/photos/' + ph.id + '">Photo on iNaturalist</a></div>';
  }
  const storyCache = {};
  async function speciesStory(sci) {
    if (sci in storyCache) return storyCache[sci];
    const taxon = await getTaxon(sci);
    if (!taxon) return (storyCache[sci] = null);
    const tmp = document.createElement('div');
    tmp.innerHTML = taxon.wikipedia_summary || '';
    const text = (tmp.textContent || '').trim();
    let first = '';
    if (text) { const m = text.match(/^(.+?[.!?])(\s|$)/); first = (m ? m[1] : text).slice(0, 300); }
    let similar = [];
    try {
      const r = await fetch(INAT + '/identifications/similar_species?taxon_id=' + taxon.id);
      if (r.ok) similar = ((await r.json()).results || []).map(x => x.taxon || {})
        .filter(t => t.name && t.name !== sci).slice(0, 3).map(t => t.preferred_common_name || t.name);
    } catch (e) { /* lookalikes are optional */ }
    return (storyCache[sci] = {summary: first, wiki: taxon.wikipedia_url, similar});
  }

  function openDetails(sci) {
    const s = species.find(x => x.sci === sci);
    if (!s) return;
    const month = cur.month, mx = Math.max(...s.counts) || 1, W = 300, H = 170;
    let bars = '';
    s.counts.forEach((v, i) => {
      const h = v / mx * (H - 40), x = 8 + i * 24;
      bars += '<rect x="' + x + '" y="' + (H - 22 - h) + '" width="19" height="' + h + '" rx="3" fill="' +
        (i + 1 === month ? '#ffd68c' : '#6f78c4') + '"><title>' + MONTHS[i] + ': ' + v + ' sightings</title></rect>' +
        '<text x="' + (x + 9.5) + '" y="' + (H - 7) + '" text-anchor="middle">' + 'JFMAMJJASOND'[i] + '</text>';
    });
    const order = s.counts.map((v, i) => [v, i]).sort((a, b) => b[0] - a[0]).slice(0, 3).filter(x => x[0] > 0).map(x => x[1]).sort((a, b) => a - b);
    const names = order.map(i => MONTHS[i]), total = s.counts.reduce((a, b) => a + b, 0) || 1;
    const share = order.reduce((a, i) => a + s.counts[i], 0) / total;
    const joined = names.length > 1 ? names.slice(0, -1).join(', ') + ' and ' + names[names.length - 1] : names[0] || '';
    $('#dlgbody').innerHTML = '<h3>' + esc(s.name) + '</h3><div class="note">' + esc(s.sci) + ' · ' + esc(s.group) + '</div>' +
      '<div class="dlg-grid"><div id="photo" class="note">Loading a photo…</div><div>' +
      '<svg class="chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Sightings by month">' + bars + '</svg>' +
      (joined ? '<p><b>Best months:</b> ' + joined + ', which hold ' + Math.round(share * 100) + '% of its sightings.</p>' : '') +
      '<p>In ' + MONTHS[month - 1] + ' it is at ' + Math.round(s.counts[month - 1] / mx * 100) + '% of its busiest month.</p></div></div>' +
      '<p class="note">Counts are research-grade iNaturalist sightings in the Dallas-Fort Worth area, 2020-2025, so they reflect what people photograph as well as the moths.</p>';
    const dlg = $('#dlg');
    if (!dlg.open) dlg.showModal();
    speciesPhoto(sci).then(ph => {
      const el = $('#photo'); if (el) el.innerHTML = photoHtml(ph, s.name);
    }).catch(() => { const el = $('#photo'); if (el) el.textContent = "Couldn't reach iNaturalist for a photo right now."; });
  }


  // ---------------------------------------------------------------- moth of the night
  let monKey = '';
  function pythonOrdinal(date) { const p = parse(date); return Math.floor(Date.UTC(p.y, p.m - 1, p.d) / 86400000) + 719163; }
  function renderMon() {
    const top = likelyOut(cur.month, Model.shiftFor(cur.month, cur.tAnom), species, 6);
    if (!top.length) return;
    const pick = top[pythonOrdinal(cur.date) % top.length], s = pick.s;
    if (monKey === s.sci) return;
    monKey = s.sci;
    $('#mon').innerHTML = '<div class="mon-grid"><div id="mon-photo" class="note">Loading a photo\u2026</div><div>' +
      '<div class="mon-name">' + esc(s.name) + '</div><div class="mon-sub">' + esc(s.sci) + ' \u00b7 ' + esc(s.group) + ' \u00b7 ' + pick.tag + '</div>' +
      '<div id="mon-story" class="note">Loading the story\u2026</div></div></div>';
    speciesPhoto(s.sci).then(ph => { if (monKey === s.sci) $('#mon-photo').innerHTML = photoHtml(ph, s.name); })
      .catch(() => { if (monKey === s.sci) $('#mon-photo').textContent = "Couldn't reach iNaturalist for a photo right now."; });
    speciesStory(s.sci).then(st => {
      if (monKey !== s.sci) return;
      let h;
      if (!st || !st.summary) h = '<p class="note">No short description is available for this species yet.</p>';
      else h = '<p>' + esc(st.summary) + '</p>' + (st.wiki ? '<p class="note">From Wikipedia, under a CC BY-SA license. <a href="' + esc(st.wiki) + '">Read more</a></p>' : '');
      if (st && st.similar.length) h += '<p><b>Lookalikes:</b> ' + st.similar.map(esc).join(', ') + '</p>' +
        '<p class="note">Suggested by iNaturalist from species that people often confuse with this one. Check wing patterns closely before you decide.</p>';
      $('#mon-story').outerHTML = h;
    }).catch(() => { if (monKey === s.sci) $('#mon-story').textContent = "Couldn't reach iNaturalist for the story right now."; });
  }

  // ---------------------------------------------------------------- field guide (Moths tab) and the About tab
  function setupLearn() {
    $('#guidenote').textContent = guide.FIELD_GUIDE_NOTE || '';
    const fams = [...new Set(species.map(s => s.family))].filter(f => guide.FIELD_GUIDE && guide.FIELD_GUIDE[f]).sort();
    const label = f => (guide.FAMILY_NAMES && guide.FAMILY_NAMES[f] ? guide.FAMILY_NAMES[f] + ' (' + f + ')' : f);
    $('#fam').innerHTML = fams.map(f => '<option value="' + esc(f) + '">' + esc(label(f)) + '</option>').join('');
    const show = () => {
      const f = $('#fam').value; if (!f) return;
      const members = species.filter(s => s.family === f).map(s => s.name);
      $('#famview').innerHTML = '<h4>' + esc(guide.FAMILY_NAMES[f] || f) + '</h4><div class="latin">' + esc(f) + '</div>' +
        '<p>' + esc(guide.FIELD_GUIDE[f]) + '</p>' +
        (members.length ? '<p class="note">Moths from this family on this page: ' + members.slice(0, 8).map(esc).join(', ') + '.</p>' : '');
    };
    $('#fam').addEventListener('change', show); show();
  }

  function renderWhy() {
    $('#whyhead').textContent = 'How temperature changes things in ' + MONTHS[cur.month - 1];
    const nf = Math.round(cur.normalF), lo = Math.max(-5, Math.min(nf - 25, Math.floor(cur.tempF) - 5));
    const hi = Math.min(112, Math.max(nf + 25, Math.ceil(cur.tempF) + 5));
    const pts = [];
    for (let t = lo; t <= hi; t++) {
      const r = Model.change(cur.month, (t - cur.normalF) / 1.8, cur.rainy, cur.cloud - cur.n.cloud, cur.moon);
      pts.push([t, r.change, r.lo, r.hi]);
    }
    const W = chartW($('#tempchart')), H = 330, L = 52, R = 14, T = 16, B = 50;
    let ymin = Math.min(0, ...pts.map(p => p[2])), ymax = Math.max(0, ...pts.map(p => p[3]));
    const pad = (ymax - ymin) * 0.06; ymin -= pad; ymax += pad;
    const X = t => L + (t - lo) / (hi - lo) * (W - L - R), Y = v => T + (ymax - v) / (ymax - ymin) * (H - T - B);
    const raw = (ymax - ymin) / 4, mag = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / mag;
    const ystep = (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * mag;
    let g = '';
    for (let v = Math.ceil(ymin / ystep) * ystep; v <= ymax + 1e-9; v += ystep) {
      g += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(v) + '" y2="' + Y(v) + '" stroke="rgba(255,214,140,0.10)"/>' +
        '<text x="' + (L - 6) + '" y="' + (Y(v) + 4) + '" text-anchor="end">' + pct(Math.abs(v) < 1e-9 ? 0 : v) + '</text>';
    }
    const step = Math.max(5, Math.round((hi - lo) / 7 / 5) * 5);
    for (let t = Math.ceil(lo / step) * step; t <= hi; t += step)
      g += '<text x="' + X(t) + '" y="' + (H - 14) + '" text-anchor="middle">' + t + '°</text>';
    g += '<text x="' + (L + (W - L - R) / 2) + '" y="' + (H - 1) + '" text-anchor="middle">Average daily temperature (°F)</text>';
    const band = pts.map(p => X(p[0]).toFixed(1) + ',' + Y(p[3]).toFixed(1)).join(' ') + ' ' +
      pts.slice().reverse().map(p => X(p[0]).toFixed(1) + ',' + Y(p[2]).toFixed(1)).join(' ');
    g += '<polygon points="' + band + '" fill="#8f93f2" opacity="0.18"/>' +
      '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(0) + '" y2="' + Y(0) + '" stroke="#9a9288" stroke-dasharray="4 4" opacity="0.7"/>' +
      '<line x1="' + X(cur.normalF) + '" x2="' + X(cur.normalF) + '" y1="' + T + '" y2="' + (H - B) + '" stroke="#9a9288" stroke-dasharray="2 4" opacity="0.5"/>' +
      '<polyline fill="none" stroke="#ffd68c" stroke-width="2.5" points="' + pts.map(p => X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1)).join(' ') + '"/>';
    const cx = X(cur.tempF), cy = Y(cur.r.change);
    g += '<circle cx="' + cx + '" cy="' + cy + '" r="14" fill="#ffd68c" opacity="0.25"/><circle cx="' + cx + '" cy="' + cy +
      '" r="6" fill="#ffd68c"/><text x="' + cx + '" y="' + (cy - 20) + '" text-anchor="middle" style="font-size:14px;font-weight:600">' + pct(cur.r.change) + '</text>';
    $('#tempchart').innerHTML = '<svg class="chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Moth activity against temperature">' + g + '</svg>';
    $('#coolnote').textContent = Model.isCool(cur.month)
      ? 'In the cool months, warm spells wake moths up: each 10°F above normal is worth roughly +40%.'
      : 'In the warm months, temperature barely matters. Rain and clouds are the main weather factors.';
  }

  // ---------------------------------------------------------------- put it all together
   function lights() {
    const c = cur.shown;
    // mood: -1 = poor night, 0 = typical, +1 = standout
    const mood = clamp(c / 0.4, -1, 1);
    window.__ffcfg = {n: clamp(Math.round(15 + 30 * c), 10, 50), b: clamp(0.6 + c, 0.45, 1.0), m: 0,
                      s: 1 + 0.3 * Math.min(mood, 0)};
    $('#mood-warm').style.opacity = (0.35 * Math.max(mood, 0)).toFixed(3);
    $('#mood-cool').style.opacity = (0.30 * Math.max(-mood, 0)).toFixed(3);
    $('#moon-halo').style.opacity = (0.05 + 0.35 * cur.moon).toFixed(2);
  }

  function renderAll() {
    compute(); renderCard(); renderPick(); renderNote(); renderResult();
    renderHours(); renderMoths(); renderMon(); renderWhy(); lights();
  }

  function showTab(name, focus) {
    document.querySelectorAll('#tabs button').forEach(b => {
      const on = b.dataset.tab === name;
      b.classList.toggle('on', on); b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1;
      if (on && focus) b.focus();
    });
    document.querySelectorAll('.tabpane').forEach(p => { p.hidden = p.id !== 'tab-' + name; });
    if (cur) { renderHours(); renderWhy(); }
  }

  function setupEvents() {
    document.addEventListener('click', e => {
      const t = e.target.closest('button'); if (!t || t.disabled) return;
      if (t.dataset.date) selectDate(t.dataset.date, true);
      else if (t.dataset.pm !== undefined) { S.pm = +t.dataset.pm; renderPick(); }
      else if (t.id === 'opencal') {
        S.view = 'cal';
        S.pm = Math.max(calMonths().findIndex(x => S.date.startsWith(iso(x.y, x.m, 1).slice(0, 8))), 0);
        renderPick();
        const f = document.querySelector('#pickbody .cal-day.on, #pickbody .cal-day:not(.past)'); if (f) f.focus();
      }
      else if (t.id === 'backweek') {
        S.view = 'week'; renderPick();
        const f = document.querySelector('#pickbody .wk-row.on, #pickbody .wk-row'); if (f) f.focus();
      }
      else if (t.id === 'calinfo') { S.info = !S.info; renderPick(); $('#calinfo').focus(); }
      else if (t.dataset.details) openDetails(t.dataset.details);
      else if (t.id === 'reset') { S.fid++; renderAll(); }
      else if (t.id === 'more') { S.more = !S.more; renderMoths(); }
      else if (t.id === 'dlgclose') $('#dlg').close();
      else if (t.closest('#tabs')) showTab(t.dataset.tab);
    });
    // arrow keys move between the week rows, the calendar days and the tabs
    document.addEventListener('keydown', e => {
      const t = e.target, keys = {ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1};
      if (!(e.key in keys) || !t.closest) return;
      let list = null, step = keys[e.key];
      if (t.closest('.wk')) list = [...document.querySelectorAll('#pickbody .wk-row')];
      else if (t.closest('.cal')) {
        list = [...document.querySelectorAll('#pickbody .cal-day:not(:disabled)')];
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') step *= 7;
      } else if (t.closest('#tabs')) {
        const tabs = [...document.querySelectorAll('#tabs button')], i = tabs.indexOf(t);
        if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); showTab(tabs[(i + step + tabs.length) % tabs.length].dataset.tab, true); }
        return;
      }
      if (!list) return;
      const i = list.indexOf(t); if (i < 0) return;
      const j = clamp(i + step, 0, list.length - 1);
      e.preventDefault(); list[j].focus();
    });
    ['temp', 'cloud', 'moon', 'rain'].forEach(id => $('#' + id).addEventListener('input', () => {
      compute(); S.adjusted = true; renderCard(); renderNote(); renderResult(); renderMoths(); renderWhy(); lights();
    }));
    // a link opened in a tab that already shows the page
    window.addEventListener('hashchange', () => { const d = dateFromHash(); if (d !== S.date) { viewFor(d); selectDate(d, true); } });
    let rt; window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { if (cur) { renderHours(); renderWhy(); } }, 150); });
    $('#q').addEventListener('input', renderMoths);
    $('#grp').addEventListener('change', renderMoths);
    $('#dlg').addEventListener('click', e => { if (e.target === $('#dlg')) $('#dlg').close(); });
  }

  async function start() {
    const [model, sp, gd] = await Promise.all(['model', 'species', 'guide'].map(n => fetch('data/' + n + '.json').then(r => r.json())));
    Model.load(model); species = sp; guide = gd;
    const groups = [...new Set(species.map(s => s.group))].sort();
    $('#grp').innerHTML = ['All groups'].concat(groups).map(g => '<option>' + esc(g) + '</option>').join('');
    S.date = dateFromHash();
    const mi = calMonths().findIndex(x => S.date.startsWith(iso(x.y, x.m, 1).slice(0, 8)));
    S.pm = Math.max(mi, 0);
    setupLearn(); setupEvents(); renderAll();
    try {
      const f = await fetchForecast();
      fcDays = f.days; hourly = f.hourly;
    } catch (err) { fcFailed = true; fcDays = []; }
    viewFor(S.date);
    renderAll();
  }
  start();
})();
