// The page every reel is drawn on. It loads the plan, the timing and the look, then
// waits. window.seek(t) draws any moment from the time alone, so frames can be filmed in any order.
import { makeClock } from './time.js';
import { makeCaptions } from './captions.js';
import { planShots } from './plan.js';
import { showCover } from './cover.js';

const query = new URLSearchParams(location.search), root = document.getElementById('root');
const getJson = async (url) => { const r = await fetch(url); if (!r.ok) throw Error(`Can't read ${url}`); return r.json(); };

try {
  const reel = await getJson('/@reel/reel.json'), timing = await getJson('/@timing');
  const clock = makeClock(timing), { shots, problems } = planShots(reel, clock);
  if (problems.length) throw Error(problems.join('\n'));
  const look = await import(`/crew/looks/${reel.look}/look.js`);
  for (const [name, file] of Object.entries(look.fonts)) document.fonts.add(await new FontFace(name, `url(/crew/looks/${reel.look}/assets/${file})`, { weight: '100 900' }).load());
  const own = reel.scenes && (await import(`/@reel/${reel.scenes}`)).default;
  const tail = reel.tail ?? 1.4, length = timing.total + tail;
  const captions = makeCaptions(root, timing, { ...look.captions, hot: reel.hot, ...reel.captions });
  if (reel.progress) root.insertAdjacentHTML('beforeend', `<div id="bar" style="position:absolute;z-index:50;left:0;top:0;width:100%;height:14px;transform-origin:0 0;background:${reel.progress === true ? '#ffc23c' : reel.progress}"></div>`);
  const bar = document.getElementById('bar');
  const film = await look.start({ root: document.getElementById('art'), reel, timing, clock, shots, own, length, captions });
  window.INFO = { length, cues: film.cues, cuts: film.cuts };
  window.seek = (t) => { film.draw(t); captions.draw(t); if (bar) bar.style.transform = `scaleX(${Math.min(1, t / length)})`; return 1; };
  window.problems = () => [...(film.problems?.() ?? []), ...captions.problems()];
  window.cover = () => showCover({ root, reel, look, captions, seek: window.seek });
  if (query.has('t')) window.seek(+query.get('t'));
} catch (e) { window.FAILED = e.message; document.body.textContent = e.message; throw e; }
