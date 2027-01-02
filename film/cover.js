// Shared cover: a moment from the film with a short title, sized to fill the width.
export function showCover({ root, reel, look, captions, seek }) {
  const c = reel.cover;
  if (!c?.lines?.length) throw Error('reel.json needs "cover": {"at": 4.2, "lines": ["THREE", "SHORT *LINES*"]}. Stars mark the coloured word.');
  const words = c.lines.join(' ').split(/\s+/).length;
  if (words > 6) throw Error(`The cover has ${words} words. Use six at most.`);
  seek(c.at ?? 1); captions.hide();
  const art = root.querySelector('#art'), st = { ...look.cover, ...c };
  art.style.transformOrigin = '50% 50%';
  art.style.transform = `translateY(${st.shift ?? 0}px) scale(${st.zoom ?? 1})`;
  const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  root.insertAdjacentHTML('beforeend', `<div id="cover" style="position:absolute;z-index:60;left:60px;right:60px;top:${st.top}px;text-align:center;font-family:${st.font};font-weight:900;color:${st.ink};letter-spacing:-.04em;line-height:.96;white-space:nowrap">${c.lines.map((l) => `<div><span style="display:inline-block">${esc(l).replace(/\*(.+?)\*/g, `<b style="font-weight:900;color:${st.accent}">$1</b>`)}</span></div>`).join('')}</div>`);
  const box = root.querySelector('#cover'); let size = st.size ?? 190;
  const wide = () => Math.max(...[...box.querySelectorAll('span')].map((e) => e.offsetWidth));
  do { box.style.fontSize = `${size}px`; size -= 2; } while (size > 60 && (wide() > 960 || box.offsetHeight > (st.height ?? 470)));
  if (size < 92) throw Error('The cover title is too small to read on a phone. Use shorter lines.');
  return 1;
}
