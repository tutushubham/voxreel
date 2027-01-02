// Explainer kit: cards, arrows, icons, step tags and entrances, on top of art.js.
const bg = c => `<rect x="-300" y="-300" width="1680" height="2520" fill="${c}"/>`;
const floor = (y, c, d) => g('', poly([[-200, y], [1280, y - 8], [1280, 2200], [-200, 2200]], c, 4) + poly([[-200, y + 40], [1280, y + 34], [1280, 2200], [-200, 2200]], d, 3), 'pc');
const hills = (y, c, k = 60) => g('', poly([[-250, y + k], [60, y - k], [330, y + k * .4], [620, y - k * .8], [900, y + k * .5], [1330, y - k * .6], [1330, 2200], [-250, 2200]], c, 8), 'pc');
const tx = (x, y, s, size, fill = C.dark, a = 'middle') => `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" text-anchor="${a}">${s}</text>`;
const mono = (x, y, s, size, fill = C.dark, a = 'start') => `<text class="mono" x="${x}" y="${y}" font-size="${size}" fill="${fill}" text-anchor="${a}">${s}</text>`;
const card = (id, x, y, w, h, fill, inner = '', r = 0) => at(x, y, 1, g(id, sheet(-w / 2, -h / 2, w, h, fill) + inner, 'pc'), r);
const slip = (id, x, y, w, h, fill, inner = '', r = 0) => at(x, y, 1, g(id, box(-w / 2, -h / 2, w, h, fill) + inner, 'pc'), r);
const stepTag = (n, k, s) => { const w = 150 + s.length * 33; return at(540, 190, 1, g('tag' + n, box(-w / 2, -48, w, 98, C.cream) + blob(-w / 2 + 14, 0, 58, 58, C.red, 14) + tx(-w / 2 + 14, 24, k, 68, C.cream) + tx(36, 21, s, 58), 'pc')); };
const arrow = (id, x1, y1, x2, y2, c = C.cream, w = 13) => { const a = Math.atan2(y2 - y1, x2 - x1), h = 34, p = q => `${(x2 - h * Math.cos(a + q)).toFixed(1)} ${(y2 - h * Math.sin(a + q)).toFixed(1)}`; return g(id, stroke(`M${x1} ${y1} L${x2} ${y2} M${p(.6)} L${x2} ${y2} L${p(-.6)}`, c, w)); };
const cross = (id, w, h, c = C.red, t = 26) => g(id, stroke(`M${-w} ${-h} L${w} ${h} M${w} ${-h} L${-w} ${h}`, c, t));
const okDot = (x, y, s = 1, c = C.green) => at(x, y, s, blob(0, 0, 44, 44, c, 14) + tick(-2, 2, .55, C.cream));
const noDot = (x, y, s = 1) => at(x, y, s, blob(0, 0, 44, 44, C.red, 14) + stroke('M-16 -16 L16 16 M16 -16 L-16 16', C.cream, 11));
const codeSheet = (id, x, y, s = 1, n = 6) => at(x, y, s, g(id, sheet(-115, -135, 230, 270) + lines(-91, -101, 190, n, 36, 14), 'pc'));
const icon = {
  diff: box(-46, -40, 92, 22, '#8fc79b', 1) + box(-46, -10, 70, 22, '#f0a08a', 1) + box(-46, 20, 84, 22, '#8fc79b', 1),
  files: at(-10, -8, .3, sheet(-115, -135, 230, 270) + lines(-85, -90, 180, 5, 40, 20)) + at(18, 12, .3, sheet(-115, -135, 230, 270) + lines(-85, -90, 180, 5, 40, 20)),
  ticket: poly([[-52, -34], [52, -34], [52, -10], [40, 0], [52, 10], [52, 36], [-52, 36], [-52, 10], [-40, 0], [-52, -10]], C.amber, 1) + box(-26, -14, 52, 9, C.dark, 1) + box(-26, 6, 36, 9, C.dark, 1),
  rules: box(-34, -46, 68, 92, C.red, 1) + box(-20, -26, 40, 8, C.cream, 1) + box(-20, -8, 40, 8, C.cream, 1) + box(-20, 10, 26, 8, C.cream, 1),
  key: c => blob(-46, 0, 36, 36, c, 14) + blob(-46, 0, 15, 15, C.dark, 10) + box(-14, -10, 100, 20, c, 1) + box(48, 6, 16, 28, c, 1) + box(72, 6, 14, 22, c, 1),
  lock: stroke('M-26 -8 V-32 A26 26 0 0 1 26 -32 V-8', C.dark, 13) + box(-42, -12, 84, 66, C.amber, 1) + blob(0, 18, 10, 10, C.dark, 8),
  chat: poly([[-50, -38], [50, -38], [50, 22], [6, 24], [-16, 50], [-18, 24], [-50, 22]], C.amber, 1) + box(-32, -20, 64, 9, C.dark, 1) + box(-32, 0, 44, 9, C.dark, 1),
  form: box(-38, -48, 76, 96, C.cream, 1) + [0, 1, 2].map(i => box(-26, -32 + i * 26, 14, 14, C.red, 1) + box(-4, -30 + i * 26, 30, 9, C.dark, 1)).join(''),
  ladder: stroke('M-28 -48 V48 M28 -48 V48 M-28 -26 H28 M-28 0 H28 M-28 26 H28', C.amber, 11),
};
// ---- time helpers
const T = window.TIMING, DUR = T.total, starts = T.scenes.map(s => s.start), sceneIn = starts.map((s, i) => i ? Math.max(s - .28, 0) : 0);
const W = (n, word, k = 0) => { const a = starts[n - 1], b = starts[n] ?? 1e9, hit = T.words.filter(w => w.start >= a - .05 && w.start < b - .05 && w.word.toLowerCase().replace(/[^a-z']/g, '') === word); if (!hit[k]) throw Error(`no word ${word} (${k}) in scene ${n}`); return hit[k].start; };
gsap.defaults({smoothOrigin: false});
const tl = gsap.timeline({paused: true, defaults: {lazy: false, smoothOrigin: false}});
const _set = tl.set.bind(tl); tl.set = (q, v, t) => { if (!t) gsap.set(q, v); return _set(q, v, t); };
const st = d => `steps(${Math.max(2, Math.round(d * 12))})`;
const to = (q, d, v, t) => tl.to(q, {duration: d, ease: st(d), ...v}, t);
const show = (q, t) => tl.set(q, {autoAlpha: 1}, t), hide = (q, t = 0) => tl.set(q, {autoAlpha: 0}, t);
const mood = (id, m, t) => { tl.set(`.${id}-mood`, {autoAlpha: 0}, t); tl.set(`#${id}-${m}`, {autoAlpha: 1}, t); };
const rot = (q, o, r, d, t) => to(q, d, {rotation: r, svgOrigin: o}, t), pose = (q, o, r) => tl.set(q, {rotation: r, svgOrigin: o}, 0);
const R = {L: '84 335', R: '462 335', H: '270 290'}, M = {L: '88 335', R: '312 335', H: '200 280'};
const pop = (q, t) => { tl.set(q, {autoAlpha: 0, scale: .3, svgOrigin: '0 0'}, 0); show(q, t); to(q, .17, {scale: 1.12, svgOrigin: '0 0'}, t); to(q, .16, {scale: 1, svgOrigin: '0 0'}, t + .17); };
const slam = (q, t) => { tl.set(q, {autoAlpha: 0, scale: 2, svgOrigin: '0 0'}, 0); show(q, t); to(q, .17, {scale: .95, svgOrigin: '0 0'}, t); to(q, .16, {scale: 1, svgOrigin: '0 0'}, t + .17); };
const inn = (q, t, dir = 'l', d = .3) => { const v = {l: {x: -1200}, r: {x: 1200}, t: {y: -1400}, b: {y: 1700}}[dir]; tl.set(q, {autoAlpha: 0, ...v, rotation: dir === 'l' ? -8 : 8, svgOrigin: '0 0'}, 0); show(q, t); to(q, d, {x: 0, y: 0, rotation: 0, svgOrigin: '0 0'}, t); };
const out = (q, t, dir = 'l', d = .3) => { to(q, d, {l: {x: -1300}, r: {x: 1300}, t: {y: -1500}, b: {y: 1900}}[dir], t); hide(q, t + d + .02); };
const wipe = (q, t, d = .35) => { tl.set(q, {clipPath: 'inset(-20% 100% -20% -20%)'}, 0); tl.to(q, {clipPath: 'inset(-20% -20% -20% -20%)', duration: d, ease: st(d)}, t); };
const shake = (q, t, a = 14) => [a, -a, a * .6, -a * .4, 0].forEach((x, i) => tl.set(q, {y: x, x: -x * .5}, t + i / 15));
const wig = (q, t, n = 2, a = 4) => { for (let i = 0; i < n; i++) { to(q, .12, {rotation: a, svgOrigin: '0 0'}, t + i * .28); to(q, .12, {rotation: 0, svgOrigin: '0 0'}, t + .14 + i * .28); } };
const blink = (id, t) => { tl.set(`#${id}-eyes`, {scaleY: .1, svgOrigin: '270 176'}, t); tl.set(`#${id}-eyes`, {scaleY: 1, svgOrigin: '270 176'}, t + .12); };
const nod = (id, o, t, n = 2, a = 5) => { for (let i = 0; i < n; i++) { rot(`#${id}-head`, o, a, .12, t + i * .3); rot(`#${id}-head`, o, 0, .12, t + .15 + i * .3); } };
const cues = [];   // sounds, read by sound.py
const snd = (name, t, g = 1) => cues.push([name, +t.toFixed(3), g]);
