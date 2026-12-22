// Shareable 4:5 cards from results/*.csv.   node research/pivots/cards/make_cards.js [nq es gc]
// Writes cards/<symbol>/NN-name.png (2160 x 2700). Every number is read from the result files.
const {chromium} = require('playwright'), fs = require('fs'), path = require('path');
const RES = path.join(__dirname, '../results/');
const csv = (n) => { const [h, ...r] = fs.readFileSync(RES + n + '.csv', 'utf8').trim().split(/\r?\n/).map((l) => l.split(','));
  return r.map((x) => Object.fromEntries(h.map((k, i) => [k, x[i] === '' ? null : isNaN(x[i]) ? x[i] : +x[i]]))).filter((x) => !x.years || x.years === 'all'); };
const T = Object.fromEntries(['play_likelihood', 'play_again', 'play_time', 'play_next', 'onr_groups', 'onr_hits', 'pwhl_when', 'pwhl_summary'].map((n) => [n, csv(n)]));
const INK = '#191919', MUTE = '#666666', LINE = '#e4e4e4', PALE = '#f1f1f1', BLUE = '#257de0', LIGHT = '#b6d5f8', ORANGE = '#f47230', GREY = '#c9c9c9';
const W = 1080, H = 1350, M = 80;
const p = (x) => x == null ? '–' : x > 0 && x < .005 ? '<1%' : Math.round(100 * x) + '%';
const t = (x, y, s, o = {}) => `<text x="${x}" y="${y}" font-size="${o.s ?? 26}" fill="${o.c ?? INK}" font-weight="${o.w ?? 400}" text-anchor="${o.a ?? 'start'}">${s}</text>`;
const ln = (x1, y1, x2, y2, c = LINE, w = 2, d = '') => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${c}" stroke-width="${w}" ${d && `stroke-dasharray="${d}"`}/>`;
// bar growing right from x: square at the baseline, rounded at the data end
const bar = (x, y, w, h, c) => { w = Math.max(w, 0); const r = Math.min(6, w); return `<path d="M${x} ${y}h${w - r}q${r} 0 ${r} ${r}v${h - 2 * r}q0 ${r} ${-r} ${r}h${r - w}z" fill="${c}"/>`; };
const rect = (x, y, w, h, c, r = 0) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}" rx="${r}"/>`;
const NAME = {PWH: 'Prior week high', PWL: 'Prior week low', PDH: 'Prior day high', PDL: 'Prior day low', PP: 'Pivot (PP)'};
const FROM = {nq: 'Jun 2010', es: 'Dec 2011', gc: 'Aug 2013'};

function cards(sym) {
  const S = sym.toUpperCase(), out = [];
  const get = (tab, q) => T[tab].find((r) => r.symbol === sym && Object.entries(q).every(([k, v]) => r[k] === v));
  const card = (name, title, sub, body, note) => out.push([name, `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">${rect(0, 0, W, H, '#ffffff')}
    ${title.map((s, i) => t(M, 125 + 62 * i, s, {s: 54, w: 700})).join('')}
    ${sub.map((s, i) => t(M, 125 + 62 * title.length - 6 + 36 * i, s, {s: 27, c: MUTE})).join('')}${body}
    ${ln(M, H - 128, W - M, H - 128)}${note.map((s, i) => t(M, H - 92 + 29 * i, s, {s: 21, c: MUTE})).join('')}</svg>`]);
  const src = `${S} futures, 1-minute data, ${FROM[sym]} to Dec 2026. Past frequencies, not a forecast.`;
  const HIT = 'Hit = price trades at the level. Overnight 18:00–09:30 ET, RTH 09:30–16:00 ET.';
  const MAIN = ['PWH', 'PWL', 'PDH', 'PDL'];

  { // 1 overnight -> RTH
    const L = ['PWH', 'PWL', 'PDH', 'PDL', 'PP', 'R1', 'S1', 'R2', 'S2'], x = (v) => 380 + v * 600; let b = '', y = 460;
    b += `<circle cx="${M + 9}" cy="360" r="9" fill="${BLUE}"/>` + t(M + 30, 369, 'Hit overnight', {s: 25}) + `<circle cx="${M + 239}" cy="360" r="9" fill="${GREY}"/>` + t(M + 260, 369, 'Not hit overnight', {s: 25});
    for (const l of L) { const a = get('play_again', {level: l});
      b += t(M, y + 9, NAME[l] ?? l, {s: 28}) + ln(x(a.rth_no_on), y, x(a.rth_on), y, LINE, 6) + `<circle cx="${x(a.rth_no_on)}" cy="${y}" r="12" fill="${GREY}"/><circle cx="${x(a.rth_on)}" cy="${y}" r="12" fill="${BLUE}"/>`
        + t(x(a.rth_no_on) - 24, y + 9, p(a.rth_no_on), {s: 26, c: MUTE, a: 'end'}) + t(x(a.rth_on) + 24, y + 9, p(a.rth_on), {s: 28, w: 700}); y += 82; }
    card('01-overnight-hit', ['Hit overnight?', 'How often RTH hits it again'], [`${S}: % of days RTH trades at the level`], b, [HIT, src]); }

  { // 2 distance
    const B = ['0-0.1', '0.1-0.25', '0.25-0.5', '0.5-1', '1+'], LB = ['Under 0.1', '0.1–0.25', '0.25–0.5', '0.5–1', 'Over 1']; let b = '';
    MAIN.forEach((l, i) => { const X = M + (i % 2) * 480, Y = 390 + (i >> 1) * 415, r = get('play_likelihood', {level: l});
      b += t(X, Y, NAME[l], {s: 30, w: 700}); B.forEach((k, j) => { const y = Y + 34 + j * 62, v = r['rth ' + k];
        b += t(X, y + 27, LB[j], {s: 24, c: MUTE}) + bar(X + 135, y + 4, 215 * v, 30, BLUE) + t(X + 135 + 215 * v + 12, y + 28, p(v), {s: 26, w: 700}); }); });
    card('02-distance', ['How far away is the level', 'at the 09:30 open?'], [`${S}: % of days RTH hits it, by distance from the open`], b, ['Distance is in prior-day ranges: 0.5 = half of yesterday’s high-to-low range.', src]); }

  { // 3 time of day
    let b = ''; ['PDH', 'PDL'].forEach((l, i) => { const Y = 400 + i * 415, r = get('play_time', {level: l, arrives: 'both'}), top = r['09:30'];
      b += t(M, Y, NAME[l], {s: 30, w: 700}) + t(W - M, Y, `${p(r['by 10:00'])} by 10:00 · ${p(r['by 12:00'])} by 12:00`, {s: 26, a: 'end'});
      for (let q = 0; q < 13; q++) { const m = 570 + 30 * q, k = `${String(m / 60 | 0).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`, x = M + q * 71.5, h = 235 * r[k] / top, y0 = Y + 300;
        b += `<path d="M${x} ${y0}v${-(h - 6)}q0 -6 6 -6h44q6 0 6 6v${h - 6}z" fill="${q ? LIGHT : BLUE}"/>` + (q < 3 ? t(x + 28, y0 - h - 10, p(r[k]), {s: 24, w: 700, a: 'middle'}) : '') + (q % 2 ? '' : t(x + 28, y0 + 32, k, {s: 21, c: MUTE, a: 'middle'})); }
      b += ln(M, Y + 300, W - M, Y + 300, GREY); });
    card('03-time-of-day', ['When does RTH first hit', 'the prior day’s high or low?'], [`${S}: share of first RTH hits in each half hour, ET`], b, ['Only days on which RTH hit the level. Prior day = futures day, 18:00–17:00 ET.', src]); }

  { // 4 after the hit
    let b = '', y = 446; const lg = [[BLUE, 'Kept going first'], [GREY, 'Neither'], [ORANGE, 'Turned back first']]; let lx = M;
    for (const [c, s] of lg) { b += rect(lx, 358, 22, 22, c, 4) + t(lx + 32, 378, s, {s: 25}); lx += 60 + s.length * 14; }
    for (const [l, a, s] of [['PWH', 'below', 'Up into prior week high'], ['PDH', 'below', 'Up into prior day high'], ['R1', 'below', 'Up into R1'], ['PWL', 'above', 'Down into prior week low'], ['PDL', 'above', 'Down into prior day low'], ['S1', 'above', 'Down into S1']]) {
      const r = get('play_next', {level: l, arrives: a, when: 'all'}), A = r['thf0.25'], B = r['bkf0.25'], N = 1 - A - B, w = W - 2 * M;
      b += t(M, y, s, {s: 28}) + t(W - M, y, `${Math.round(r.n).toLocaleString('en-US')} days`, {s: 23, c: MUTE, a: 'end'}); let x = M;
      for (const [v, c, f] of [[A, BLUE, '#fff'], [N, GREY, INK], [B, ORANGE, '#fff']]) { b += rect(x, y + 16, v * w - 4, 46, c, 6) + (v > .045 ? t(x + v * w / 2 - 2, y + 48, p(v), {s: 25, w: 700, c: f, a: 'middle'}) : ''); x += v * w; }
      y += 128; }
    card('04-after-the-hit', ['Price reaches the level.', 'Then what?'], [`${S}: which came first after the first RTH hit, a quarter-range move`, 'on through the level or a quarter-range move back'], b, ['Quarter-range = 0.25 of the prior day’s high-to-low range. Neither = not reached by 16:00.', src]); }

  { // 5 overnight size
    const Z = ['small', 'normal', 'big', 'very big'], LB = ['Small', 'Normal', 'Big', 'Very big']; let b = '';
    [['up', 'Overnight up', ['R1', 'R2', 'R3']], ['down', 'Overnight down', ['S1', 'S2', 'S3']]].forEach(([d, h, L], i) => { const X = M + i * 480;
      b += t(X, 375, h, {s: 30, w: 700}); L.forEach((l, k) => { const Y = 430 + k * 262; b += t(X, Y, 'RTH hits ' + l, {s: 26, c: MUTE});
        Z.forEach((z, j) => { const v = get('onr_hits', {type: 'floor', size: z, direction: d, level: l})?.hit, y = Y + 16 + j * 50;
          b += t(X, y + 25, LB[j], {s: 24}) + bar(X + 105, y + 3, 330 * v, 28, j > 1 ? BLUE : LIGHT) + t(X + 117 + 330 * v, y + 27, p(v), {s: 25, w: 700}); }); }); });
    card('05-overnight-size', ['Big overnight range?', 'Which pivots RTH reaches'], [`${S}: % of days RTH hits each floor pivot, by overnight size`], b, ['Size vs the 20-day median: small under 0.75×, big over 1.25×, very big over 1.75×.', 'A session that opens past a pivot and never comes back to it doesn’t count as a hit.', src]); }

  // 6-9 scenario ladders
  [['big+', 'up', 'Big overnight, up'], ['big+', 'down', 'Big overnight, down'], ['small', 'up', 'Small overnight, up'], ['small', 'down', 'Small overnight, down']].forEach(([z, d, title], i) => {
    const g = get('onr_groups', {size: z, direction: d}), L = ['R3', 'R2', 'R1', 'PP', 'S1', 'S2', 'S3'].map((l) => get('onr_hits', {type: 'floor', size: z, direction: d, level: l}));
    const hi = Math.max(g.x_rthH, L[0].pos) + .06, lo = Math.min(g.x_rthL, L[6].pos) - .06, Y = (v) => 420 + (hi - v) / (hi - lo) * 720; let b = '';
    const by = (k) => L.reduce((a, r) => r[k] > a[k] ? r : a), top = by('highest'), bot = by('lowest');
    b += t(M, 366, 'Typical session', {s: 24, c: MUTE}) + t(W - M, 366, 'RTH hits it', {s: 24, c: MUTE, a: 'end'});
    for (const r of L) b += ln(M + 60, Y(r.pos), 590, Y(r.pos), LINE, 2) + t(M, Y(r.pos) + 9, r.level, {s: 27, w: 700}) + bar(620, Y(r.pos) - 14, 330 * r.hit, 28, r === top || r === bot ? BLUE : LIGHT) + t(W - M, Y(r.pos) + 10, p(r.hit), {s: 29, w: 700, a: 'end'});
    const candle = (x, o, h, l, c, s, col) => ln(x, Y(h), x, Y(l), col, 5) + rect(x - 42, Math.min(Y(o), Y(c)), 84, Math.max(Math.abs(Y(o) - Y(c)), 5), col, 5) + t(x, 1195, s, {s: 25, a: 'middle', c: MUTE});
    b += candle(245, g.x_onO, g.x_onH, g.x_onL, g.x_rthO, 'Overnight', '#8a8a8a') + candle(450, g.x_rthO, g.x_rthH, g.x_rthL, g.x_rthC, 'RTH', INK);
    card(`0${6 + i}-scenario-${z.replace('+', '')}-${d}`.replace(/^0(\d\d)/, '$1'), [title], [`${S}: ${Math.round(g.days)} days. Most common highest pivot hit in RTH: ${top.level} (${p(top.highest)}).`, `Most common lowest: ${bot.level} (${p(bot.lowest)}).`, `RTH takes out the overnight high ${p(g.new_hi)} of the time, the low ${p(g.new_lo)}.`], b,
      [`${z === 'small' ? 'Small = under 0.75×' : 'Big = over 1.25×'} the 20-day median overnight range. Candles use median prices.`, src]); });

  // 10-13 if / then paths
  [['PWH', 'below', 1], ['PWL', 'above', -1], ['PDH', 'below', 1], ['PDL', 'above', -1]].forEach(([l, a, up], i) => {
    const r = get('play_next', {level: l, arrives: a, when: 'all'}), g = get('play_again', {level: l}), A = r['thf0.25'], B = r['bkf0.25'];
    const Y0 = 740, y = (v) => Y0 - up * v * 1.3; let b = '';
    b += ln(M, Y0, 760, Y0, INK, 3) + t(M, up > 0 ? Y0 - 18 : Y0 + 38, NAME[l], {s: 27, w: 700});
    b += ln(M, y(200), 760, y(200), GREY, 2, '8 8') + t(M, y(200) - 14, `0.25 range ${up > 0 ? 'above' : 'below'}`, {s: 23, c: MUTE}) + ln(M, y(-200), 760, y(-200), GREY, 2, '8 8') + t(M, y(-200) + 32, `0.25 range ${up > 0 ? 'below' : 'above'}`, {s: 23, c: MUTE});
    const path = (P, c, w = 5) => `<polyline points="${P.map(([x, v]) => x + ',' + y(v)).join(' ')}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"/>`;
    b += path([[390, 40], [440, -15], [480, 70], [530, 35], [590, 140], [625, 105], [690, 200]], BLUE) + path([[390, 40], [430, -60], [470, -20], [530, -120], [575, -80], [690, -200]], ORANGE) + path([[390, 40], [440, 10], [490, 55], [540, -25], [600, 30], [690, 12]], '#9a9a9a');
    b += path([[170, -150], [215, -85], [250, -120], [310, -30], [335, -60], [390, 40]], INK, 6) + `<circle cx="372" cy="${Y0}" r="11" fill="${INK}" stroke="#fff" stroke-width="4"/>`;
    const lab = (v, n, s, c) => `<circle cx="690" cy="${y(v)}" r="10" fill="${c}" stroke="#fff" stroke-width="3"/>` + t(790, y(v) + 8, n, {s: 60, w: 700}) + t(790, y(v) + 44, s, {s: 24, c: MUTE});
    b += lab(200, p(A), up > 0 ? 'keeps going up' : 'keeps going down', BLUE) + lab(12, p(1 - A - B), 'neither by 16:00', '#9a9a9a') + lab(-200, p(B), up > 0 ? 'turns back down' : 'turns back up', ORANGE);
    b += t(M, 1126, `RTH closes ${up > 0 ? 'above' : 'below'} it:`, {s: 27}) + t(M + 270, 1126, p(r.close_through), {s: 27, w: 700}) + t(M, 1176, `RTH hits it at all: ${p(g.rth_on)} if hit overnight, ${p(g.rth_no_on)} if not`, {s: 27});
    card(`${10 + i}-if-${l.toLowerCase()}`, [`If RTH opens ${up > 0 ? 'below' : 'above'} the`, `${NAME[l].toLowerCase()} and reaches it…`], [`${S}: what came first, over ${Math.round(r.n).toLocaleString('en-US')} days`], b, ['Paths are illustrations, not price data. Range = the prior day’s high-to-low range.', src]); });

  { // 14 weekly
    const D = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']; let b = '';
    ['PWH', 'PWL'].forEach((s, i) => { const Y = 400 + i * 415, w = get('pwhl_when', {side: s}), q = get('pwhl_summary', {side: s, open: 'all'});
      b += t(M, Y, NAME[s], {s: 30, w: 700}) + t(M, Y + 38, `Taken in ${p(q.taken)} of weeks. The week then closes beyond it ${p(q.closed_beyond_if_taken)} of the time.`, {s: 25, c: MUTE});
      D.forEach((d, j) => { const y = Y + 66 + j * 54; b += t(M, y + 26, d, {s: 26}) + bar(M + 80, y + 3, 1150 * w[d], 30, j ? LIGHT : BLUE) + t(M + 94 + 1150 * w[d], y + 27, p(w[d]), {s: 26, w: 700}); }); });
    card('14-prior-week', ['Which day first takes', 'the prior week’s high or low?'], [`${S}: share of weeks in which it was taken`], b, ['Taken = price trades beyond the level. Week = Sunday 18:00 to Friday 17:00 ET.', src]); }
  return out;
}

(async () => {
  const b = await chromium.launch(), syms = process.argv.slice(2);
  await Promise.all((syms.length ? syms : ['nq', 'es', 'gc']).map(async (s) => {
    const pg = await b.newPage({viewport: {width: W, height: H}, deviceScaleFactor: 2}), dir = path.join(__dirname, s);
    fs.mkdirSync(dir, {recursive: true});
    for (const [n, svg] of cards(s)) {
      await pg.setContent(`<body style="margin:0;font-family:Inter,'Helvetica Neue',Arial,sans-serif">${svg}`);
      const bad = await pg.evaluate(() => [...document.querySelectorAll('text')].filter((e) => { const r = e.getBoundingClientRect(); return r.right > 1003 || r.left < 0; }).map((e) => e.textContent));
      if (bad.length) console.log(s, n, 'too wide:', bad);
      await pg.screenshot({path: path.join(dir, n + '.png')});
    }
  }));
  await b.close();
})();
