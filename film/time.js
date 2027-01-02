// Shared timing: finds when words are spoken, and splits the words into captions.
// Used by the page that draws a reel and by the command line, so it has no imports.

export const clean = (s) => s.toLowerCase().replace(/[‘’]/g, "'").replace(/[^\p{L}\p{N}]/gu, '');
const tokens = (s) => s.split(/\s+/).map(clean).filter(Boolean);

/** Scenes may be a list, or an object keyed by scene id. Always returns a list. */
export const sceneList = (timing) => Object.values(timing.scenes);

export function makeClock(timing) {
  const starts = sceneList(timing).map((s) => s.start);
  const inScene = (n) => {
    const from = starts[n - 1] - 0.05, to = (starts[n] ?? 1e9) - 0.05;
    return timing.words.filter((w) => w.start >= from && w.start < to);
  };
  /** When a phrase is spoken in scene n. nth picks a repeat; end gives when it finishes. */
  const when = (n, phrase, nth = 0, end = false) => {
    if (!(n >= 1 && n <= starts.length)) throw Error(`There is no scene ${n}. The script has ${starts.length}.`);
    const words = inScene(n), want = tokens(phrase);
    if (!want.length) throw Error(`Scene ${n}: the phrase "${phrase}" has no words in it.`);
    let left = nth;
    for (let i = 0; i + want.length <= words.length; i++)
      if (want.every((p, j) => clean(words[i + j].word) === p) && left-- === 0)
        return end ? words[i + want.length - 1].end : words[i].start;
    throw Error(`Scene ${n} never says "${phrase}"${nth ? ` ${nth + 1} times` : ''}. It says: "${words.map((w) => w.word).join(' ')}"`);
  };
  return { starts, when, total: timing.total };
}

/** Reads script.md: one "# heading" per scene, then the spoken words. */
export function readScript(text) {
  const scenes = text.split(/^#+ .*$/m).slice(1).map((s) => s.replace(/\s+/g, ' ').trim()).filter(Boolean);
  if (!scenes.length) throw Error('The script has no scenes. Start each one with a line such as "# Scene 1".');
  return scenes;
}

/** Guessed timing at a steady pace, to plan pictures before a voice is recorded. */
export function draftTiming(scenes, perMinute = 190) {
  const words = [], list = []; let t = 0;
  for (const text of scenes) {
    const start = t;
    for (const word of text.split(' ')) {
      const d = (60 / perMinute) * (0.55 + 0.09 * Math.min(word.length, 10));
      words.push({ word, start: +t.toFixed(3), end: +(t + d * 0.92).toFixed(3) });
      t += d + (/[.?!]["”]?$/.test(word) ? 0.3 : /,$/.test(word) ? 0.12 : 0);
    }
    list.push({ start: +start.toFixed(3), duration: +(t - start).toFixed(3) });
  }
  return { draft: true, total: +t.toFixed(3), scenes: list, words };
}

/** Short caption groups that never run across a scene or a sentence. */
export function captionGroups(timing, { max = 25, comma = 11 } = {}) {
  const words = timing.words.map((w) => ({ ...w })), starts = sceneList(timing).map((s) => s.start), groups = [];
  let g = [];
  words.forEach((w, i) => {
    g.push(w);
    const next = words[i + 1], len = g.map((x) => x.word).join(' ').length;
    const newScene = !next || starts.some((x) => x > w.start + 0.01 && x <= next.start + 0.01);
    if (newScene || /[.?!]["”]?$/.test(w.word) || (/,$/.test(w.word) && len > comma) || len + next.word.length > max) { groups.push(g); g = []; }
  });
  for (let i = groups.length - 1; i > 0; i--) {   // don't leave one word alone
    const a = groups[i - 1], b = groups[i];
    if (b.length === 1 && !/[.?!,]$/.test(a.at(-1).word) && a.length > 2) b.unshift(a.pop());
  }
  return groups.map((ws, i) => ({ words: ws, from: i ? ws[0].start - 0.06 : 0, to: groups[i + 1] ? groups[i + 1][0].start - 0.06 : timing.total + 9 }));
}
