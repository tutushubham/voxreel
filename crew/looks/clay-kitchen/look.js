// Clay look: soft 3D figures and props on a coloured floor. Draws the shared shots, or a reel's own scenes.
import * as T from 'three';
import * as kit from './kit.js';
const { C, E, N, Node, Chef, nodes, cues, sortKeys, setParent, to, pop, gone, drop, hop, shake, snd, grp, mk, box, ball, cyl, txt, tick, cross } = kit;

const paper = (w, h, write, d, o) => kit.paper(w, h, write, { rx: -.14, ...d }, o);   // tilted back a little, to catch the light

export const fonts = { Ar: 'archivo.woff2' };
export const captions = { style: 'pop', font: 'Ar', top: 236, height: 250, size: 104, spacing: -4, ink: C.dark, hotInk: '#c92f1b', max: 25, comma: 11 };
export const cover = { font: 'Ar', top: 290, height: 470, ink: C.dark, accent: '#c92f1b', shift: 190, zoom: 1.12 };
const COLOURS = { yellow: '#efcd6e', blue: '#a9cbdc', peach: '#f4b48c', lilac: '#cdbcec', mint: '#a5d9c4', sand: '#f1dfb8', teal: '#2c6a66', night: '#26335c' };
const DARK = new Set(['teal', 'night']), ORDER = ['yellow', 'blue', 'peach', 'mint', 'lilac', 'sand'];

export async function start({ root, reel, timing, clock, shots, own, length, captions: cap }) {
  const r = new T.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  r.setSize(1080, 1920); r.shadowMap.enabled = true; r.shadowMap.type = T.PCFSoftShadowMap; r.toneMapping = T.ACESFilmicToneMapping; r.toneMappingExposure = 1.15;
  root.insertAdjacentHTML('beforebegin', '<div id="bg" style="position:absolute;inset:0"></div>');
  root.insertAdjacentHTML('afterend', '<div id="wipe" style="position:absolute;left:50%;top:62%;width:2700px;height:2700px;border-radius:50%;display:none"></div>');
  root.append(r.domElement);
  const bg = document.getElementById('bg'), wipe = document.getElementById('wipe');
  const s = new T.Scene(), cam = new T.PerspectiveCamera(24, 1080 / 1920, .1, 100);
  const hemi = new T.HemisphereLight(0xfff3dc, 0xc98a3a, 1.7); s.add(hemi);
  const key = new T.DirectionalLight(0xffffff, 3); key.position.set(-5, 10, 7); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -6, right: 6, top: 7, bottom: -6 }); key.shadow.radius = 6; key.shadow.bias = -.0006; s.add(key);
  const floor = new T.Mesh(new T.PlaneGeometry(80, 80), new T.ShadowMaterial({ color: '#5a2c10', opacity: .32 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; s.add(floor);

  const sets = [], problems = [];
  // One camera set-up and everything in it. Works for the shared shots and for a reel's own scenes.
  const set = (t, colour, fn, ink = C.dark) => {
    const g = new T.Group(); setParent(g);
    const c = new Node(new T.Object3D(), { x: 0, y: 6.2, z: 19.5, tx: 0, ty: 1.1, tz: 0 }); c.draw = () => {};
    sets.push({ t, bg: colour, g, cam: c, ink }); fn(c, t);
  };
  const move = (c, p, t, d = 1.2, e = E.io) => to(c, p, t, d, e);
  const api = { ...kit, T, set, cam: move, W: clock.when, ST: clock.starts, TM: timing };
  if (own) own(api);
  const used = own ? 0 : shots.length;
  shots.forEach((q, i) => {
    const name = q.colour ?? ORDER[i % ORDER.length], colour = COLOURS[name] ?? name, end = shots[i + 1]?.start ?? length;
    set(i ? q.start - .12 : 0, colour, (c, t) => draw[q.type]({ q, c, t, end, move, who: { ...reel.character, ...q.character }, fit: (x, str, px, py, max, size, col, al) => fit(problems, i + 1, x, str, px, py, max, size, col, al) }), DARK.has(name) ? C.cream : C.dark);
  });
  if (used + sets.length === 0) throw Error('This reel draws nothing.');
  sets.sort((a, b) => a.t - b.t);
  sets.forEach((q) => { q.nodes = nodes.filter((n) => { let o = n.o; while (o) { if (o === q.g) return true; o = o.parent; } return n === q.cam; }); s.add(q.g); });
  sortKeys();

  let current = -1;
  return {
    cues, cuts: sets.map((q) => +q.t.toFixed(3)), problems: () => problems,
    draw(t) {
      let i = sets.length - 1; while (i > 0 && sets[i].t > t) i--;
      const q = sets[i], next = sets[i + 1];
      if (i !== current) {
        sets.forEach((x) => { x.g.visible = x === q; }); bg.style.background = q.bg;
        const dark = q.ink !== C.dark; cap.colours({ ink: q.ink, hotInk: dark ? '#ffc64a' : '#c92f1b' });
        hemi.intensity = dark ? 1.45 : 1.7; key.intensity = dark ? 2.6 : 3; floor.material.color.set(dark ? '#05070f' : '#5a2c10'); floor.material.opacity = dark ? .42 : .32; current = i;
      }
      const stepped = Math.floor(t * 12 + 1e-6) / 12;   // figures move 12 times a second, like stop motion. The camera stays smooth.
      q.nodes.forEach((n) => n.at(n === q.cam ? t : Math.max(stepped, q.t)));
      const v = q.cam.v, D = 1.2; cam.position.set(v.tx + (v.x - v.tx) * D, v.ty + (v.y - v.ty) * D + .45, v.tz + (v.z - v.tz) * D); cam.lookAt(v.tx, v.ty + .45, v.tz); r.render(s, cam);
      const d = next && next.bg !== q.bg ? (t - (next.t - .22)) / .22 : -1;
      if (d > 0) { wipe.style.display = 'block'; wipe.style.background = next.bg; wipe.style.transform = `translate(-50%,-50%) scale(${d * d * (3 - 2 * d) * 1.02})`; } else wipe.style.display = 'none';
    },
  };
}

// Writes text as large as fits. Reports text too small to read on a phone.
function fit(problems, shot, x, str, px, py, max, size, col = C.dark, al = 'center') {
  for (; size > .1; size -= .01) { x.font = `900 ${size}px Ar`; if (x.measureText(str).width <= max) break; }
  if (size < .17) problems.push(`Shot ${shot}: "${str}" is too long to read at this size.`);
  txt(x, str, px, py, size, col, al);
}
const split = (str, max = 16) => str.split(' ').reduce((a, w) => { const l = a.at(-1); (l && `${l} ${w}`.length <= max) ? a[a.length - 1] = `${l} ${w}` : a.push(w); return a; }, []);
const sheet = (w, h, lines, d, f, { bg = '#fff8e8', edge = 'cream', col = C.dark, size = .46 } = {}) =>
  paper(w, h, (x) => lines.forEach((l, i) => f(x, l, w / 2, h * (i + .5) / lines.length + .015, w - .3, Math.min(size, h / lines.length * .72), col)), d, { bg, edge, th: .1 });
const figure = ({ kind = 'helper', colour = 'mint', head = 'cream', hat = false } = {}, d = {}) =>
  kind === 'person' ? new Chef({ person: 1, head: colour === 'mint' ? '#c98d62' : colour, body: 'night' }, d) : new Chef({ body: colour, head, nohat: !hat }, d);
const MOOD = { happy: 0, flat: 1, surprised: 2, sad: 3 };
const TINT = [C.mint, C.blue, C.peach, C.lil, C.must], EDGE = ['mint', 'blue', 'peach', 'lil', 'must'];

const draw = {
  title({ q, c, t, end, move, who, fit: f }) {
    c.d.z = 17; c.d.ty = 1.45;
    const k = figure(who, { x: 0, z: .9, s: 1.25, m: MOOD[q.mood] ?? 0 }); hop(k, t + .05, .25);
    const l = split(q.text), h = l.length * .55 + .3, at = q.t ?? t + .25;
    const b = sheet(4.1, h, l, { y: 2.3 + h / 2, z: -.2 }, f, { size: .5 }); pop(b, at); to(k, { al: 2.5, ar: 2.5 }, at, .2); to(k, { al: .45, ar: .45 }, at + 1, .3);
    move(c, { z: 15.8 }, t, end - t, E.lin);
  },
  number({ q, c, t, end, move, who, fit: f }) {
    c.d.z = 16; c.d.ty = 1.5; const at = q.t ?? t + .15;
    const n = paper(3.7, 2.7, (x) => { f(x, String(q.value), 1.85, 1.1, 3.3, 1.9, C.tom); f(x, q.label, 1.85, 2.3, 3.3, .42); }, { y: 2.2, z: -.1 }); pop(n, at); snd('thump', at + .05); shake(n, at + .4, 4, .03);
    const k = figure(who, { x: -1.2, z: 1.7, s: .85, m: 1 }); hop(k, t, .15); to(k, { m: 2, hy: .4 }, at, .1); hop(k, at, .35);
    move(c, { z: 14.9 }, t, end - t, E.lin);
  },
  list({ q, c, t, end, move, fit: f }) {
    c.d.z = 17; c.d.ty = 1.55; const n = q.items.length, head = q.title ? .85 : 0, step = Math.min(.95, (4 - head) / n), top = 3.75;
    if (q.title) pop(paper(4.1, .7, (x) => f(x, q.title, 2.05, .36, 3.7, .42, '#fff4df'), { y: top - .35, z: -.1 }, { bg: C.dark, edge: 'dark', th: .1 }), t + .1);
    q.items.forEach((it, i) => {
      const y = top - head - step * (i + .5), b = paper(4.1, step * .86, (x, w, h) => f(x, it.text, .85, h / 2 + .01, 3.0, h * .56, C.dark, 'left'), { x: 0, y, z: 0 }, { bg: '#fff8e8', edge: EDGE[i % 5], th: .16 });
      const X = b.d.x; b.d.x = i % 2 ? 6 : -6; to(b, { x: X }, it.t - .12, .3); snd('slide', it.t - .12);
      const m = it.mark === 'no' ? cross({ x: -1.65, y, z: .25 }, .42) : it.mark === 'yes' ? tick({ x: -1.65, y, z: .25 }, .5) : grp((g) => mk(ball(), TINT[i % 5], [0, 0, 0], g, .15), { x: -1.65, y, z: .2 });
      pop(m, it.t + .25, 1, 1); snd(it.mark === 'no' ? 'no' : 'pop', it.t + .25);
    });
    move(c, { z: 16.2 }, t, end - t, E.lin);
  },
  compare({ q, c, t, end, move, fit: f }) {
    c.d.z = 17; c.d.ty = 1.5; const win = q.winner, at = q.t;
    ['left', 'right'].forEach((side, i) => {
      const d = q[side], x = i ? 1.08 : -1.08, sub = d.text ? split(d.text, 12) : [], col = i ? C.mint : C.peach;
      const b = paper(2, 3.1, (g) => { g.fillStyle = col; g.fillRect(0, 0, 2, .75); f(g, d.title, 1, .39, 1.75, .36); sub.forEach((l, j) => f(g, l, 1, 1.25 + j * .42, 1.75, .3)); }, { x, y: 1.95, z: 0 });
      pop(b, d.t ?? t + .15 + i * .25);
      if (!win || at === undefined) return;
      const good = win === side; pop((good ? tick : cross)({ x, y: .75, z: .35 }, good ? 1 : 1.0), at + (good ? .25 : 0), 1, 1); snd(good ? 'good' : 'no', at + (good ? .25 : 0));
      to(b, good ? { s: 1.07 } : { y: 1.75, rz: i ? -.07 : .07 }, at + .05, .25);
    });
    move(c, { z: 16.3 }, t, end - t, E.lin);
  },
  flow({ q, c, t, end, move, fit: f }) {
    c.d.z = 17.5; c.d.ty = 1.55; const n = q.steps.length, gap = 4.1 / n, stop = q.stopAt;
    const y = (i) => 3.6 - gap * (i + .5), X = 1.55;
    grp((g) => mk(cyl(.05, .05, gap * (n - 1)), 'dark', [0, 0, 0], g), { x: X, y: (y(0) + y(n - 1)) / 2, z: -.1 });
    q.steps.forEach((s, i) => {
      const b = paper(2.9, gap * .74, (x, w, h) => { f(x, String(i + 1), .33, h / 2 + .01, .5, Math.min(.42, h * .6), C.tom); f(x, s.text, .68, h / 2 + .01, 2.05, Math.min(.4, h * .56), C.dark, 'left'); }, { x: -.62, y: y(i), z: 0 }, { bg: '#fff8e8', edge: EDGE[i % 5], th: .16 }); pop(b, t + .1 + i * .08, 1, i > 0);
      to(b, { s: 1.07 }, s.t, .12); to(b, { s: 1 }, s.t + .3, .3);
      const no = stop === i + 1; pop(grp((g) => mk(ball(), no ? 'tom' : 'green', [0, 0, 0], g, .13), { x: X, y: y(i), z: 0 }), s.t + .1, 1, 1); snd(no ? 'no' : 'tick', s.t + .1); if (no) shake(b, s.t + .15, 6, .05);
    });
    const k = figure({ kind: 'helper', colour: 'must' }, { x: X + .05, y: y(0) - .3, z: .6, s: .5 }); pop(k, t + .3, .5, 1);
    q.steps.forEach((s, i) => { if (i && !(stop && i >= stop)) { to(k, { y: y(i) - .3 }, s.t - .2, .32, E.io); } }); if (stop) to(k, { m: 3 }, q.steps[stop - 1].t + .1, .1);
    move(c, { z: 16.7 }, t, end - t, E.lin);
  },
  stamp({ q, c, t, end, move, who, fit: f }) {
    c.d.z = 16; c.d.ty = 1.5; const at = q.t ?? t + .9, col = q.good === false ? C.tom : C.green;
    const k = paper(3, 3, (x) => { x.fillStyle = C.blue; x.fillRect(0, 0, 3, .7); f(x, q.card, 1.5, .37, 2.7, .42); (q.text ? split(q.text, 15) : []).slice(0, 3).forEach((l, i) => f(x, l, 1.5, 1.1 + i * .42, 2.6, .3)); }, { x: .35, y: 2.0, z: 0 }); pop(k, t + .1);
    const s = kit.stamp(q.stamp, { x: .35, y: 1.25, z: .26, rx: -.14, rz: .12, s: 0 }, { col, w: 2.5, h: .8, size: Math.min(.6, 3.3 / q.stamp.length) }); to(s, { s: 1.8 }, at - .01, 0); to(s, { s: 1 }, at, .12, E.in); snd('thump', at + .1); shake(k, at + .12, 4, .05);
    const g = figure(who, { x: -1.45, z: 1.3, s: 1, ar: .4 }); hop(g, t, .2); to(g, { ar: 2.6 }, at - .4, .3); to(g, { ar: 1.2 }, at - .02, .1, E.in); to(g, { m: q.good === false ? 3 : 0, ar: .5 }, at + .4, .2);
    move(c, { z: 15.2 }, t, end - t, E.lin);
  },
  talk({ q, c, t, end, move, who, fit: f }) {
    c.d.z = 17; c.d.ty = 1.5; const two = q.lines.some((l) => l.who === 2), n = q.lines.length;
    const A = figure(who, { x: two ? -1.15 : 0, z: .9, s: 1.15, hy: two ? .35 : 0 }), B = two && figure({ kind: 'helper', colour: 'peach', head: 'blue', ...q.other }, { x: 1.15, z: .9, s: 1.15, hy: -.35 }); [A, B].forEach((k, i) => k && hop(k, t + i * .1, .2));
    q.lines.forEach((l, i) => {
      const side = two ? (l.who === 2 ? 1 : -1) : 0, rows = split(l.text, 17), h = rows.length * .42 + .24, last = i === n - 1;
      const b = sheet(two ? 3.1 : 3.9, h, rows, { x: side * .5, y: 2.25 + h / 2, z: -.1 }, f, { bg: '#fffdf6', size: .34 }); pop(b, l.t); const k = side > 0 ? B : A;
      to(k, { m: MOOD[l.mood] ?? 0, [side > 0 ? 'al' : 'ar']: 1.9 }, l.t, .2); to(k, { [side > 0 ? 'al' : 'ar']: .45 }, l.t + .7, .3); if (!last) { const nx = q.lines[i + 1]; gone(b, nx.t - .18); }
    });
    move(c, { z: 16 }, t, end - t, E.lin);
  },
};
