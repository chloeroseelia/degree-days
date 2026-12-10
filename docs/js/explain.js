/* One plain sentence (or a few) saying what drives the forecast, built from Model.parts().
   No page code here, so it can be checked in node. */
(function (root) {
  'use strict';
  const BIG = 0.10, SMALL = 0.015;
  const size = e => (Math.abs(e) >= BIG ? 'big' : Math.abs(e) >= SMALL ? 'small' : 'none');
  const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
  const list = xs => (xs.length < 2 ? xs.join('') : xs.slice(0, -1).join(', ') + ' and ' + xs[xs.length - 1]);
  // whole clauses take a comma before the last 'and': "temperature is right at normal, and there's no rain"
  const clauses = xs => (xs.length < 2 ? xs.join('') : xs.slice(0, -1).join(', ') + ', and ' + xs[xs.length - 1]);
  const verb = (xs, one, many) => (xs.length === 1 ? one : many);
  const NONE = {temp: 'temperature is right at normal', cloud: 'cloud is about usual',
                moon: 'the moon is about half lit', rain: "there's no rain"};

  // o: {parts: [{key, effect}], tempAnom, cloudAnom, moon (0 to 1 lit), cool, monthName, tonight}
  function sentence(o) {
    const night = o.tonight ? 'tonight' : 'this night';
    const phrase = p => {
      if (p.key === 'temp') return o.tempAnom > 0 ? 'the warmth' : 'the cold';
      if (p.key === 'cloud') return o.cloudAnom < 0 ? 'a clear sky' : 'heavy cloud';
      if (p.key === 'moon') return p.effect > 0 ? (o.moon <= 0.1 ? 'a new moon' : 'a dark moon') : 'a bright moon';
      return 'rain';
    };
    const sorted = o.parts.slice().sort((a, b) => Math.abs(b.effect) - Math.abs(a.effect));
    const active = sorted.filter(p => size(p.effect) !== 'none');
    const quiet = ['temp', 'cloud', 'moon', 'rain'].filter(k => !active.some(p => p.key === k));
    const out = [];

    if (!active.length) {
      out.push('Conditions are right at normal for ' + o.monthName + ', so expect a typical night.');
    } else {
      const lead = active[0];
      if (size(lead.effect) === 'big') {
        out.push(cap(phrase(lead)) + ' is doing most of the ' + (lead.effect > 0 ? 'work.' : 'damage.'));
        const rest = active.slice(1), pos = rest.filter(p => p.effect > 0).map(phrase), neg = rest.filter(p => p.effect < 0).map(phrase);
        if (pos.length && neg.length) {
          out.push(cap(list(pos)) + ' ' + verb(pos, 'helps', 'help') + ' a little, but ' + list(neg) + ' ' +
                   verb(neg, 'takes', 'take') + ' some off.');
        } else if (pos.length) {
          out.push(cap(list(pos)) + ' ' + (lead.effect > 0 ? verb(pos, 'adds', 'add') + ' a little more.' : verb(pos, 'helps', 'help') + ' a little.'));
        } else if (neg.length) {
          out.push(cap(list(neg)) + ' ' + verb(neg, 'takes', 'take') + (lead.effect < 0 ? ' a little more off.' : ' a little off.'));
        }
      } else {
        const pos = active.filter(p => p.effect > 0).map(phrase), neg = active.filter(p => p.effect < 0).map(phrase);
        if (pos.length) out.push(cap(list(pos)) + ' ' + verb(pos, 'nudges', 'nudge') + ' ' + night + ' up a little.');
        if (neg.length) out.push(cap(list(neg)) + ' ' + verb(neg, 'pulls', 'pull') + ' ' + (pos.length ? 'it' : night) + ' down a little.');
      }
      if (quiet.length) out.push(cap(clauses(quiet.map(k => NONE[k]))) + '.');
    }
    const temp = o.parts.find(p => p.key === 'temp');
    if (!o.cool && temp && size(temp.effect) !== 'big') out.push('Temperature barely matters this time of year.');
    return out.join(' ');
  }

  // a night past the forecast: only the moon is known
  function outlook(o) {
    const m = o.parts.find(p => p.key === 'moon'), sz = size(m.effect);
    const moonSays = sz === 'none' ? 'The moon is about half lit, so it makes little difference.'
      : m.effect > 0 ? cap(o.moon <= 0.1 ? 'a new moon' : 'a dark moon') + ' helps a little.'
      : 'A bright moon takes a little off.';
    return "The weather for this night isn't known yet, so only the moon counts. " + moonSays;
  }

  root.Explain = {sentence, outlook, size};
})(typeof window !== 'undefined' ? window : globalThis);
