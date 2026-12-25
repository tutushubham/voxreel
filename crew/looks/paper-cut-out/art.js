// Paper cut-out drawing kit: rough-cut shapes, the robot, the people, the bug.
let _s = 7;
const rnd = () => ((_s = (_s * 16807) % 2147483647) / 2147483647);
const C = {sage:'#5f6f52',dark:'#26301f',cream:'#fdf6e3',amber:'#ffc23c',red:'#e4572e',brown:'#3a2d23',wood:'#8a5a3c',bot:'#cfd6c4',botL:'#eef0e2',botD:'#a9b59a',navy:'#2b3c4e',terra:'#b5533a',plum:'#54405a',green:'#3f8f5b',sky:'#7fa8a5',sand:'#eadbb6'};
function rough(pts, amp = 3, seg = 46, close = true) {
  let d = '';
  const n = pts.length;
  for (let i = 0; i < (close ? n : n - 1); i++) {
    const [x1, y1] = pts[i], [x2, y2] = pts[(i + 1) % n], L = Math.hypot(x2 - x1, y2 - y1), k = Math.max(1, Math.round(L / seg));
    for (let j = 0; j < k; j++) {
      const t = j / k, a = j ? amp : amp * .4;
      d += `${d ? 'L' : 'M'}${(x1 + (x2 - x1) * t + (rnd() - .5) * 2 * a).toFixed(1)} ${(y1 + (y2 - y1) * t + (rnd() - .5) * 2 * a).toFixed(1)}`;
    }
  }
  return close ? d + 'Z' : d + `L${pts[n - 1]}`;
}
const poly = (pts, fill, amp = 2.5, x = '') => `<path d="${rough(pts, amp)}" fill="${fill}" ${x}/>`;
const box = (x, y, w, h, fill, amp = 2.5, o = '') => { const j = () => (rnd() - .5) * Math.min(w, h) * .05; return poly([[x + j(), y + j()], [x + w + j(), y + j()], [x + w + j(), y + h + j()], [x + j(), y + h + j()]], fill, amp, o); };
const blob = (cx, cy, rx, ry, fill, n = 14, o = '') => poly(Array.from({length: n}, (_, i) => { const a = i / n * 6.2832; return [cx + Math.cos(a) * rx * (1 + (rnd() - .5) * .05), cy + Math.sin(a) * ry * (1 + (rnd() - .5) * .05)]; }), fill, .8, o);
const sheet = (x, y, w, h, fill = C.cream) => box(x - 5, y - 5, w + 10, h + 11, '#fffdf4', 5) + box(x, y, w, h, fill, 3);
// Outer group moves; inner group carries the shadow and the hand-made wobble.
const g = (id, inner, cls = '') => /pc/.test(cls) ? `<g ${id ? `id="${id}"` : ''}><g class="pc" style="--p:${(rnd() * 6).toFixed(1)}">${inner}</g></g>` : `<g ${id ? `id="${id}"` : ''} class="${cls}">${inner}</g>`;
const at = (x, y, s, inner, r = 0) => `<g transform="translate(${x} ${y}) rotate(${r}) scale(${s})">${inner}</g>`;
const txt = (x, y, s, size, fill = C.dark, o = '') => `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" ${o}>${s}</text>`;
const hand = (x, y, s, size, fill = C.dark, o = '') => `<text class="hand" x="${x}" y="${y}" font-size="${size}" fill="${fill}" ${o}>${s}</text>`;
const mid = 'text-anchor="middle"';
const lines = (x, y, w, n, gap = 34, th = 13, cols = [C.sage, C.red, C.amber, C.sky, '#b9b39c']) => Array.from({length: n}, (_, i) => { const a = .22 + rnd() * .3, ind = (i % 4 === 0 ? 0 : i % 4 === 3 ? .08 : .16) * w; return box(x + ind, y + i * gap, w * a, th, cols[i * 3 % 5], 1) + box(x + ind + w * a + 14, y + i * gap, w * (.12 + rnd() * .22), th, cols[(i * 2 + 4) % 5], 1); }).join('');
const stroke = (d, c, w, o = '') => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${o}/>`;

// Robot, 540 x 760. Feet at y=760. Parts: arms, head, lid, eye moods, chest.
function robot(id, {armL = '', armR = '', chest = '', brain = ''} = {}) {
  const eye = (m, s) => g(`${id}-${m}`, s, `${id}-mood`);
  const arm = (x, sgn, end) => `<path d="${rough([[x - 24, 330], [x + 24, 330], [x + 20 + sgn * 26, 440], [x + 16 + sgn * 20, 548], [x - 22 + sgn * 20, 548], [x - 20 + sgn * 24, 440]], 2)}" fill="${C.bot}"/>` + blob(x + sgn * 20, 560, 34, 32, C.brown, 10) + end;
  return g(id, 
    g(`${id}-legs`, box(150, 590, 62, 130, C.botD) + box(320, 590, 62, 130, C.botD) + poly([[120, 712], [226, 706], [232, 762], [108, 762]], C.brown) + poly([[306, 706], [412, 712], [424, 762], [300, 762]], C.brown), 'pc') +
    g(`${id}-armL`, arm(84, -1, armL), 'pc') +
    g(`${id}-body`, poly([[92, 300], [452, 288], [470, 606], [80, 616]], C.bot) + poly([[150, 372], [392, 364], [396, 512], [146, 520]], C.botD) + blob(110, 325, 9, 9, C.botD, 8) + blob(432, 316, 9, 9, C.botD, 8) + chest, 'pc') +
    g(`${id}-head`, 
      g(`${id}-brain`, brain) +
      box(225, 262, 90, 48, C.brown) +
      g(`${id}-lid`, box(258, 6, 24, 60, C.brown) + blob(270, -4, 27, 27, C.red, 12) + poly([[58, 62], [480, 48], [484, 104], [56, 114]], '#f8f9ee'), 'pc') +
      g(`${id}-skull`, poly([[57, 104], [484, 94], [492, 282], [50, 296]], C.botL) + poly([[104, 116], [440, 108], [446, 244], [98, 252]], C.dark) + box(30, 150, 26, 74, C.botD) + box(486, 142, 26, 74, C.botD) +
        g(`${id}-eyes`,
          eye('ok', blob(196, 176, 32, 32, C.amber, 16) + blob(346, 172, 32, 32, C.amber, 16) + blob(205, 167, 9, 9, C.cream, 8) + blob(355, 163, 9, 9, C.cream, 8)) +
          eye('happy', stroke('M162 192 Q196 134 230 190', C.amber, 17) + stroke('M312 188 Q346 130 380 186', C.amber, 17)) +
          eye('flat', box(160, 168, 74, 18, C.amber, 1) + box(310, 164, 74, 18, C.amber, 1)) +
          eye('lost', stroke('M196 146 a30 30 0 1 1 -29 24 M212 134 l-16 12 14 17', C.amber, 12) + stroke('M346 142 a30 30 0 1 1 -29 24 M362 130 l-16 12 14 17', C.amber, 12)) +
          eye('no', stroke('M160 152 L232 178', C.red, 17) + stroke('M382 148 L310 174', C.red, 17) + blob(200, 198, 19, 19, C.red, 10) + blob(342, 194, 19, 19, C.red, 10)))) , 'pc') +
    g(`${id}-armR`, arm(462, 1, armR), 'pc'));
}
// Person, 400 x 760, seen to the waist or full length.
function person(id, {skin = '#a9683f', hair = '#1f1a17', shirt = C.amber, shirtD = '#e0a21f', style = 0, armL = '', armR = '', extra = ''} = {}) {
  const mood = (m, s) => g(`${id}-${m}`, s, `${id}-mood`);
  const arm = (x, sgn, end) => poly([[x - 30, 330], [x + 30, 326], [x + 28 + sgn * 26, 450], [x + 20 + sgn * 24, 552], [x - 24 + sgn * 24, 552], [x - 28 + sgn * 20, 450]], shirtD) + blob(x + sgn * 23, 570, 29, 31, skin, 11) + end;
  const hairs = [
    poly([[84, 150], [80, 70], [130, 18], [214, 2], [292, 30], [322, 88], [314, 156], [296, 108], [240, 84], [176, 104], [116, 98], [104, 152]], hair, 4),
    poly([[70, 300], [66, 110], [110, 30], [200, 4], [290, 28], [334, 110], [332, 300], [288, 312], [300, 130], [230, 92], [120, 106], [104, 170], [112, 312]], hair, 4),
    blob(200, 8, 58, 46, hair, 12) + poly([[88, 146], [86, 74], [140, 26], [212, 14], [286, 38], [318, 92], [310, 150], [290, 96], [200, 74], [112, 100]], hair, 4)][style];
  return g(id,
    box(118, 600, 74, 160, C.dark) + box(208, 600, 74, 160, C.dark) +
    g(`${id}-armL`, arm(88, -1, armL), 'pc') +
    g(`${id}-body`, poly([[88, 312], [160, 288], [240, 288], [314, 310], [326, 640], [74, 644]], shirt) + poly([[150, 288], [250, 288], [222, 352], [200, 366], [176, 352]], shirtD) + stroke('M178 356 L174 420 M222 356 L226 414', C.cream, 7) + poly([[128, 500], [272, 496], [288, 590], [114, 594]], shirtD), 'pc') +
    g(`${id}-head`, box(168, 236, 64, 70, skin) + (style === 1 ? hairs : '') + blob(86, 170, 20, 26, skin, 9) + blob(314, 168, 20, 26, skin, 9) + poly([[92, 110], [120, 60], [200, 42], [282, 60], [310, 110], [308, 196], [268, 252], [200, 272], [134, 254], [94, 198]], skin, 2) + (style === 1 ? poly([[92, 140], [100, 66], [200, 26], [300, 62], [310, 136], [240, 96], [160, 116]], hair, 3) : hairs) +
      g(`${id}-face`, blob(158, 166, 12, 14, C.dark, 9) + blob(246, 164, 12, 14, C.dark, 9) + `<g id="${id}-brows">` + stroke('M136 136 L178 130', hair, 10) + stroke('M226 128 L268 134', hair, 10) + '</g>' +
        mood('smile', poly([[158, 206], [246, 204], [232, 232], [202, 242], [172, 232]], C.cream, 1)) + mood('o', blob(202, 220, 20, 25, C.dark, 10)) + mood('flat', stroke('M170 220 L236 216', C.dark, 10))) + extra, 'pc') +
    g(`${id}-armR`, arm(312, 1, armR), 'pc'));
}
// The bug: a paper beetle, 200 x 160.
const bug = (id, c = C.red) => g(id, `<g class="legs">` + stroke('M52 60 L18 34 M46 86 L6 86 M54 112 L22 140', C.dark, 9) + '</g><g class="legs2">' + stroke('M146 60 L182 34 M152 86 L194 86 M146 112 L178 140', C.dark, 9) + '</g>' + blob(100, 34, 32, 26, C.dark, 10) + stroke('M88 14 L74 -10 M112 14 L126 -10', C.dark, 6) + blob(100, 92, 56, 58, c, 14) + stroke('M100 40 L100 148', C.dark, 6) + blob(74, 78, 11, 11, C.dark, 8) + blob(128, 80, 11, 11, C.dark, 8) + blob(76, 116, 9, 9, C.dark, 8) + blob(124, 116, 9, 9, C.dark, 8) + blob(90, 30, 6, 7, C.cream, 7) + blob(110, 30, 6, 7, C.cream, 7), 'pc');
const stamp = (id, label, c, w, size = 92) => g(id, `<g fill="none" stroke="${c}" stroke-width="11"><path d="${rough([[-w / 2, -70], [w / 2, -70], [w / 2, 66], [-w / 2, 66]], 3)}"/></g>` + txt(0, size * .33, label, size, c, mid + ' letter-spacing="2"'), 'ink');
const stampTool = (id, c = C.red) => g(id, box(-30, -170, 60, 120, C.wood) + blob(0, -186, 48, 40, C.wood, 12) + poly([[-90, -56], [90, -56], [104, 0], [-104, 0]], C.brown) + box(-100, 0, 200, 16, c), 'pc');
const tick = (x, y, s, c = C.green) => at(x, y, s, stroke('M-34 0 L-10 28 L38 -34', c, 18));
