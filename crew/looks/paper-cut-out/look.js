// Paper cut-out look: rough-cut shapes that move like stop motion. Draws the shared shots, or a reel's own scenes.
// art.js and kit.js are plain scripts, so they are loaded in order and their names are shared with this file.
/* global gsap, C, SC, tl, cues, bg, floor, sheet, box, blob, at, g, card, slip, stamp, robot, person, stroke, okDot, noDot, poly, tick,
   show, hide, mood, pop, slam, inn, to, shake, wig, snd, mid */
const HERE = '/crew/looks/paper-cut-out/';
export const fonts = { Bri: 'bri.woff2', Cav: 'cav.woff2' };
export const captions = { style: 'strip', font: 'Bri', top: 1330, height: 240, side: 60, size: 76, line: 1.24, spacing: -2, ink: '#26301f', hotInk: '#c9401d', paper: '#fdf6e3', max: 21, comma: 6 };
export const cover = { font: 'Bri', top: 200, height: 450, ink: '#fdf6e3', accent: '#ffc23c', shift: 400, zoom: 1.05 };
const COLOURS = { yellow: '#c98a1c', blue: '#2f5d80', peach: '#c0603f', mint: '#3f7a63', lilac: '#54405a', sand: '#8a6a45', green: '#5f6f52', night: '#2b3c4e' };
const ORDER = ['green', 'blue', 'peach', 'lilac', 'mint', 'night'];

const CSS = `#art svg{position:absolute;inset:0;overflow:visible;font-family:Bri;font-weight:800;letter-spacing:-.02em}
.hand{font-family:Cav;letter-spacing:0;font-weight:700}.mono{font-family:monospace}
#root{--k:0}.pc{filter:drop-shadow(4px 8px 0 rgba(20,24,16,.28));transform-box:fill-box;transform-origin:center;transform:rotate(calc(sin(var(--k)*2.3rad + var(--p)*1rad)*.35deg))}
.pc .pc{filter:drop-shadow(3px 5px 0 rgba(20,24,16,.22))}#grain{position:absolute;inset:0;z-index:30;background:url(${HERE}assets/grain.png);pointer-events:none}`;
const script = (src) => new Promise((ok, no) => { const e = document.createElement('script'); e.src = src; e.onload = ok; e.onerror = () => no(Error(`Can't load ${src}`)); document.head.append(e); });

export async function start({ root, reel, timing, clock, shots, own, length }) {
  window.TIMING = { ...timing, total: length, scenes: Object.values(timing.scenes) };
  for (const f of ['assets/gsap.min.js', 'art.js', 'kit.js']) await script(HERE + f);
  root.insertAdjacentHTML('beforebegin', `<style>${CSS}</style>`);
  root.insertAdjacentHTML('afterend', '<div id="grain"></div>');
  const problems = [], starts = clock.starts.map((s, i) => (i ? Math.max(s - .28, 0) : 0));
  const scenes = own
    ? own({ W: clock.when, ST: clock.starts, length }).map((s, i) => ({ at: s.at ?? starts[i], ...s }))
    : shots.map((q, i) => ({
      at: i ? Math.max(0, q.start - .28) : 0,
      ...draw[q.type]({ q, n: i + 1, t: i ? q.start - .28 : 0, colour: COLOURS[q.colour ?? ORDER[i % ORDER.length]] ?? q.colour, who: { ...reel.character, ...q.character }, fit: (s, x, y, max, size, fill, a) => fit(problems, i + 1, s, x, y, max, size, fill, a) }),
    }));
  // Each scene slides in over the last one, with a torn white edge.
  root.innerHTML = `<svg width="1080" height="1920" viewBox="0 0 1080 1920">${scenes.map((s, i) => `<g id="s${i + 1}">${i ? (i % 2 ? poly([[-340, -300], [-280, -300], [-280, 2220], [-340, 2220]], '#fffdf4', 16) : poly([[-300, -340], [1380, -340], [1380, -280], [-300, -280]], '#fffdf4', 16)) : ''}<g id="c${i + 1}">${s.art()}</g></g>`).join('')}</svg>`;
  scenes.forEach((s, i) => {
    const q = `#s${i + 1}`;
    if (i) { const ax = i % 2 ? 'x' : 'y'; tl.set(q, { autoAlpha: 0 }, 0); tl.set(q, { autoAlpha: 1 }, s.at); tl.fromTo(q, { [ax]: ax === 'x' ? 1420 : 2260 }, { [ax]: 0, duration: .34, ease: 'power3.out', immediateRender: false }, s.at); tl.set(`#s${i}`, { autoAlpha: 0 }, s.at + .4); snd('rustle', s.at); }
    tl.fromTo(`#c${i + 1}`, { scale: 1, svgOrigin: '540 800' }, { scale: 1.035, svgOrigin: '540 800', duration: Math.max(.1, (scenes[i + 1]?.at ?? length) - s.at), ease: 'none' }, s.at);
    s.anim();
  });
  const k = Math.round(length * 8); tl.fromTo('#root', { '--k': 0 }, { '--k': k, duration: length, ease: `steps(${k})` }, 0);
  tl.set({}, {}, length);
  return { cues, cuts: scenes.map((s) => +s.at.toFixed(3)), problems: () => problems, draw: (t) => tl.time(Math.min(t, length)) };
}

const ruler = document.createElement('canvas').getContext('2d');
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
function fit(problems, shot, s, x, y, max, size, fill = '#26301f', a = 'middle') {
  for (; size > 20; size -= 2) { ruler.font = `800 ${size}px Bri`; if (ruler.measureText(s).width <= max) break; }
  if (size < 38) problems.push(`Shot ${shot}: "${s}" is too long to read at this size.`);
  return `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" text-anchor="${a}">${esc(s)}</text>`;
}
const split = (s, max = 16) => s.split(' ').reduce((a, w) => { const l = a.at(-1); (l && `${l} ${w}`.length <= max) ? a[a.length - 1] = `${l} ${w}` : a.push(w); return a; }, []);
const BOT = { happy: 'happy', flat: 'flat', surprised: 'ok', sad: 'no' }, MAN = { happy: 'smile', flat: 'flat', surprised: 'o', sad: 'flat' };
const figure = (id, { kind = 'helper', ...o }, x, y, s) => at(x, y, s, kind === 'person' ? person(id, o) : robot(id));
const feel = (id, who, m, t) => mood(id, (who.kind === 'person' ? MAN : BOT)[m ?? 'happy'], t);
const ground = (c) => bg(c) + floor(1110, '#00000030', '#00000030');
const tints = ['#ffc23c', '#7fa8a5', '#e4572e', '#a9b59a', '#b5533a'];
// A card centred on 0,0 inside its own group, so it can pop, slide and turn about its middle.
const panel = (id, x, y, w, h, inner, fill = '#fdf6e3') => at(x, y, 1, g(id, sheet(-w / 2, -h / 2, w, h, fill) + inner, 'pc'));

const draw = {
  title({ q, n, t, colour, who, fit: f }) {
    const l = split(q.text, 14), h = l.length * 130 + 60, on = q.t ?? t + .4;
    return {
      art: () => ground(colour) + figure(`w${n}`, who, who.kind === 'person' ? 330 : 270, 560, 1) + panel(`h${n}`, 540, 340, 900, h, l.map((s, i) => f(s, 0, (i - (l.length - 1) / 2) * 130 + 38, 820, 118)).join('')),
      anim: () => { feel(`w${n}`, who, q.mood, 0); slam(`#h${n}`, on); snd('thump', on + .05); wig(`#w${n}-head`, on + .2, 2, 3); },
    };
  },
  number({ q, n, t, colour, who, fit: f }) {
    const on = q.t ?? t + .4;
    return {
      art: () => ground(colour) + panel(`h${n}`, 540, 540, 860, 640, f(String(q.value), 0, 90, 780, 420, C.red) + f(q.label, 0, 240, 780, 84)) + figure(`w${n}`, who, 40, 880, .55),
      anim: () => { feel(`w${n}`, who, 'flat', 0); slam(`#h${n}`, on); snd('thump', on + .05); shake(`#c${n}`, on + .1, 12); feel(`w${n}`, who, 'surprised', on); },
    };
  },
  list({ q, n, t, colour, fit: f }) {
    const c = q.items.length, top = q.title ? 400 : 250, step = Math.min(205, (1270 - top) / c), h = step * .82;
    return {
      art: () => bg(colour) + (q.title ? panel(`h${n}`, 540, 280, 900, 150, f(q.title, 0, 32, 820, 92, C.cream), C.dark) : '') + q.items.map((it, i) => panel(`r${n}-${i}`, 540, top + step * (i + .5), 900, h, f(it.text, -290, 26, 690, 78, C.dark, 'start') + g(`m${n}-${i}`, it.mark === 'yes' ? okDot(-370, 0) : it.mark === 'no' ? noDot(-370, 0) : blob(-370, 0, 36, 36, tints[i % 5], 14)))).join(''),
      anim: () => { if (q.title) pop(`#h${n}`, t + .3); q.items.forEach((it, i) => { inn(`#r${n}-${i}`, it.t - .15, i % 2 ? 'r' : 'l'); snd('slide', it.t - .15); hide(`#m${n}-${i}`); show(`#m${n}-${i}`, it.t + .2); snd(it.mark === 'no' ? 'no' : 'pop', it.t + .2); }); },
    };
  },
  compare({ q, n, t, colour, fit: f }) {
    const sides = ['left', 'right'], on = q.t;
    return {
      art: () => bg(colour) + sides.map((s, i) => { const d = q[s], l = d.text ? split(d.text, 11) : [], tint = i ? '#3f8f5b' : '#b5533a'; return panel(`h${n}-${i}`, 290 + i * 500, 690, 450, 800, box(-226, -402, 452, 180, tint) + f(d.title, 0, -286, 400, 84, C.cream) + l.map((x, j) => f(x, 0, -110 + j * 90, 400, 70)).join('') + (q.winner ? g(`v${n}-${i}`, q.winner === s ? okDot(0, 270, 1.8) : noDot(0, 270, 1.8)) : '')); }).join(''),
      anim: () => sides.forEach((s, i) => {
        const a = q[s].t ?? t + .4 + i * .3, win = q.winner === s; pop(`#h${n}-${i}`, a); snd('pop', a); if (!q.winner) return;
        hide(`#v${n}-${i}`); const v = (on ?? a + 1) + (win ? .25 : 0); show(`#v${n}-${i}`, v); snd(win ? 'good' : 'no', v); if (!win) to(`#h${n}-${i}`, .3, { rotation: i ? 5 : -5, y: 40, svgOrigin: '0 0' }, Math.max(v, a + .36));
      }),
    };
  },
  flow({ q, n, t, colour, fit: f }) {
    const c = q.steps.length, step = 1060 / c, h = step * .7, y = (i) => 210 + step * (i + .5), stop = q.stopAt;
    return {
      art: () => bg(colour) + stroke(`M930 ${y(0)} L930 ${y(c - 1)}`, '#00000055', 16) + q.steps.map((s, i) => panel(`r${n}-${i}`, 440, y(i), 760, h, blob(-300, 0, 50, 50, C.red, 14) + f(String(i + 1), -300, 24, 70, 68, C.cream) + f(s.text, -225, 27, 570, 80, C.dark, 'start')) + at(930, y(i), 1, blob(0, 0, 26, 26, '#00000055', 12) + g(`d${n}-${i}`, blob(0, 0, 30, 30, stop === i + 1 ? C.red : C.amber, 12)))).join('') + at(840, 0, 1, g(`w${n}x`, at(0, -110, .33, robot(`w${n}`)))),
      anim: () => {
        mood(`w${n}`, 'ok', 0); gsap.set(`#w${n}x`, { y: y(0) }); tl.set(`#w${n}x`, { y: y(0) }, 0);
        q.steps.forEach((s, i) => { pop(`#r${n}-${i}`, t + .35 + i * .09); hide(`#d${n}-${i}`); show(`#d${n}-${i}`, s.t); const no = stop === i + 1; snd(no ? 'no' : 'tick', s.t); wig(`#r${n}-${i}`, Math.max(s.t, t + .8 + i * .09), no ? 3 : 1, 3); if (i && !(stop && i >= stop)) to(`#w${n}x`, .3, { y: y(i) }, s.t - .2); });
        if (stop) mood(`w${n}`, 'no', q.steps[stop - 1].t);
      },
    };
  },
  stamp({ q, n, t, colour, who, fit: f }) {
    const on = q.t ?? t + 1, c = q.good === false ? C.red : C.green, l = q.text ? split(q.text, 15).slice(0, 3) : [];
    return {
      art: () => ground(colour) + figure(`w${n}`, who, 15, 690, .62) + panel(`h${n}`, 690, 610, 640, 780, box(-322, -392, 644, 160, '#7fa8a5') + f(q.card, 0, -284, 580, 90) + l.map((x, i) => f(x, 0, -130 + i * 90, 570, 66)).join('')) + at(690, 850, 1, `<g transform="rotate(-8)">${stamp(`z${n}`, esc(q.stamp), c, Math.min(560, q.stamp.length * 62 + 90), 96)}</g>`),
      anim: () => { feel(`w${n}`, who, 'flat', 0); pop(`#h${n}`, t + .35); snd('pop', t + .35); slam(`#z${n}`, on); snd('thump', on + .05); shake(`#c${n}`, on + .1, 14); feel(`w${n}`, who, q.good === false ? 'sad' : 'happy', on + .1); },
    };
  },
  talk({ q, n, t, colour, who, fit: f }) {
    const two = q.lines.some((l) => l.who === 2), B = { kind: 'helper', ...q.other };
    return {
      art: () => ground(colour) + figure(`w${n}`, who, two ? 40 : who.kind === 'person' ? 330 : 270, 620, two ? .9 : 1) + (two ? figure(`v${n}`, B, 580, 620, .9) : '') + q.lines.map((l, i) => { const r = split(l.text, 17), h = r.length * 96 + 60, x = two ? (l.who === 2 ? 600 : 480) : 540; return panel(`b${n}-${i}`, x, 390, 840, h, r.map((s, j) => f(s, 0, (j - (r.length - 1) / 2) * 96 + 28, 760, 84)).join('') + poly([[-30, h / 2 - 4], [30, h / 2 - 4], [0, h / 2 + 52]], C.cream, 1)); }).join(''),
      anim: () => { feel(`w${n}`, who, 'flat', 0); if (two) feel(`v${n}`, B, 'flat', 0); q.lines.forEach((l, i) => { const b = l.who === 2; pop(`#b${n}-${i}`, l.t); snd('pop', l.t); feel(b ? `v${n}` : `w${n}`, b ? B : who, l.mood, l.t); if (q.lines[i + 1]) hide(`#b${n}-${i}`, q.lines[i + 1].t - .05); }); },
    };
  },
};
