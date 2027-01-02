// Turns the shots in reel.json into exact times, and lists every mistake at once.

/** What each ready-made shot needs. Every look draws the same seven. */
export const SHOTS = {
  title: { needs: ['text'], about: 'A character and a big line of text' },
  number: { needs: ['value', 'label'], about: 'One big number and what it means' },
  list: { needs: ['items'], about: 'Two to five points, each appearing when it is said' },
  compare: { needs: ['left', 'right'], about: 'Two choices side by side, with a winner' },
  flow: { needs: ['steps'], about: 'Two to five steps in order, with something moving through them' },
  stamp: { needs: ['card', 'stamp'], about: 'A card that gets stamped' },
  talk: { needs: ['lines'], about: 'One or two characters speaking' },
};
const LIMITS = { items: [2, 5], steps: [2, 5], lines: [1, 3] };
const TEXT_MAX = { text: 34, value: 7, label: 28, title: 24, stamp: 12, card: 18 };

export function planShots(reel, clock) {
  const shots = [], problems = [];
  (reel.shots ?? []).forEach((raw, i) => {
    const name = `Shot ${i + 1} (${raw.type ?? 'no type'}, scene ${raw.scene ?? '?'})`, bad = (m) => problems.push(`${name}: ${m}`);
    const spec = SHOTS[raw.type];
    if (!spec) return bad(`there is no such shot. Use one of: ${Object.keys(SHOTS).join(', ')}.`);
    if (!(raw.scene >= 1 && raw.scene <= clock.starts.length)) return bad(`the script has scenes 1 to ${clock.starts.length}.`);
    spec.needs.filter((k) => raw[k] === undefined).forEach((k) => bad(`"${k}" is missing.`));
    const time = (phrase, nth) => { try { return clock.when(raw.scene, phrase, nth); } catch (e) { bad(e.message); return NaN; } };
    // Every "on" becomes a time. Anything without one follows the start of its shot.
    const resolve = (v) => {
      if (Array.isArray(v)) return v.map(resolve);
      if (!v || typeof v !== 'object') return v;
      const out = Object.fromEntries(Object.entries(v).map(([k, x]) => [k, resolve(x)]));
      if (v.on !== undefined) out.t = time(v.on, v.nth);
      return out;
    };
    const shot = resolve(raw);
    shot.start = raw.from === undefined ? clock.starts[raw.scene - 1] : time(raw.from, raw.fromNth);
    for (const [k, [lo, hi]] of Object.entries(LIMITS))
      if (raw[k] && !(Array.isArray(raw[k]) && raw[k].length >= lo && raw[k].length <= hi)) bad(`"${k}" needs ${lo} to ${hi} entries.`);
    for (const [k, max] of Object.entries(TEXT_MAX))
      if (raw[k] !== undefined && String(raw[k]).length > max) bad(`"${k}" is ${String(raw[k]).length} characters. Keep it to ${max} so it can be read.`);
    for (const k of ['items', 'steps', 'lines'])
      (Array.isArray(raw[k]) ? raw[k] : []).forEach((x, j) => {
        if (!x?.text) bad(`${k} ${j + 1} has no "text".`);
        else if (x.text.length > (k === 'lines' ? 40 : 24)) bad(`${k} ${j + 1} is too long to read: "${x.text}".`);
        if (x?.on === undefined) bad(`${k} ${j + 1} needs "on", the words it appears with.`);
      });
    for (const k of ['left', 'right']) if (raw[k] && !raw[k].title) bad(`"${k}" needs a "title".`);
    shots.push(shot);
  });
  if (!problems.length) {
    shots.sort((a, b) => a.start - b.start);
    if (!reel.scenes && shots.length) {
      const first = shots[0].start;
      if (first > 0.5) problems.push(`Nothing is on screen until ${first.toFixed(1)}s. Add a shot for the start of scene 1.`);
      const have = new Set(shots.map((s) => s.scene));
      clock.starts.forEach((_, i) => { if (!have.has(i + 1)) problems.push(`Scene ${i + 1} has no shot, so the picture before it would stay on screen.`); });
    }
  }
  if (!shots.length && !reel.scenes && !problems.length) problems.push('reel.json has no "shots" and no "scenes" file.');
  if (shots[0] && !problems.length && !reel.scenes) shots[0].start = 0;
  return { shots, problems };
}
