// Shared captions: the script's own words, following the voice.
// "pop" shows each word as it is spoken. "strip" shows a short line and colours the word being spoken.
// A look chooses the style and the place. Everything else is the same for every reel.
import { captionGroups, clean } from './time.js';

const CSS = `
#cap{position:absolute;z-index:40;text-align:center;text-wrap:balance}
#cap span{display:inline-block;white-space:pre}
#cap .strip{white-space:normal;padding:14px 34px 20px;clip-path:polygon(0 4%,18% 0,46% 3%,79% 0,100% 5%,99% 52%,100% 96%,71% 100%,37% 97%,12% 100%,.6% 95%,1% 48%)}`;

const clamp = (x) => Math.max(0, Math.min(1, x));

export function makeCaptions(root, timing, { style = 'pop', font, top, height, side = 70, size = 104, line = 1.08, spacing = -4, ink = '#3b1f14', hotInk = '#c92f1b', paper = '#fdf6e3', max, comma, hot = [] }) {
  root.insertAdjacentHTML('beforeend', `<style>${CSS}</style><div id="cap"></div>`);
  const el = root.querySelector('#cap'), groups = captionGroups(timing, { max, comma }), hotWords = new Set(hot.map(clean));
  Object.assign(el.style, { left: `${side}px`, right: `${side}px`, top: `${top}px`, height: `${height}px`, color: ink, fontFamily: font, fontWeight: 900, letterSpacing: `${spacing}px` });
  let shown = -1, colours = { ink, hotInk };

  const fit = () => {   // shrink until the group fits its space
    for (let s = size; ; s -= 4) {
      el.style.fontSize = `${s}px`; el.style.lineHeight = line;
      if ((el.scrollHeight <= height && el.scrollWidth <= el.clientWidth) || s <= size * 0.6) return s;
    }
  };
  const show = (i) => {
    const spans = groups[i].words.map((w) => `<span class="w${hotWords.has(clean(w.word)) ? ' hot' : ''}">${w.word.replace(/[&<]/g, (c) => (c === '&' ? '&amp;' : '&lt;'))}</span>`).join(' ');
    el.innerHTML = style === 'strip' ? `<span class="strip" style="background:${paper};transform:rotate(${i % 2 ? 0.6 : -0.7}deg)">${spans}</span>` : spans;
    fit(); shown = i;
    paint();
  };
  const paint = () => { el.style.color = colours.ink; el.querySelectorAll('.hot').forEach((e) => { e.style.color = colours.hotInk; }); };

  return {
    colours(next) { colours = { ...colours, ...next }; paint(); },
    draw(t) {
      let i = groups.length - 1;
      while (i > 0 && groups[i].from > t) i--;
      if (i !== shown) show(i);
      el.querySelectorAll('.w').forEach((e, n) => {
        if (style === 'strip') {   // the whole group is there, and the word being spoken is coloured
          const now = t >= groups[i].words[n].start - 0.03 && t < (groups[i].words[n + 1]?.start ?? groups[i].words[n].end + 0.03) - 0.03;
          e.style.color = now || e.classList.contains('hot') ? colours.hotInk : ''; return;
        }
        const x = i || n ? clamp((t - (groups[i].words[n].start - 0.06)) / 0.13) : 1;
        e.style.opacity = x > 0 ? 1 : 0;
        e.style.transform = `translateY(${(1 - x) ** 2 * 26}px) scale(${0.86 + 0.14 * (1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2)})`;
      });
    },
    /** Groups that don't fit even at the smallest size. */
    problems() {
      const bad = [], keep = shown;
      groups.forEach((g, i) => { show(i); if (el.scrollHeight > height + 2 || el.scrollWidth > el.clientWidth + 2) bad.push(`Caption at ${g.from.toFixed(1)}s doesn't fit: "${g.words.map((w) => w.word).join(' ')}"`); });
      if (keep >= 0) show(keep); else shown = -1;
      return bad;
    },
    hide: (off = true) => { el.style.display = off ? 'none' : ''; },
  };
}
