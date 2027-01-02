import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
import { captionGroups, draftTiming, makeClock, readScript } from '../time.js'; import { planShots, SHOTS } from '../plan.js';

const script = '# Scene 1\n\nIt’s an AI, and it runs. It runs again.\n\n# Scene 2\n\nThe end is near.';
const timing = draftTiming(readScript(script)), clock = makeClock(timing);
const plan = (...shots) => planShots({ shots }, clock).problems;
const title = (scene, more = {}) => ({ scene, type: 'title', text: 'Hello', ...more });

test('finds a phrase whatever its quotes, commas and capitals', () => {
  assert.equal(clock.when(1, "it's an ai and"), timing.words[0].start);
  assert.ok(clock.when(1, 'runs', 1) > clock.when(1, 'runs'));
  assert.ok(clock.when(1, 'runs', 0, true) > clock.when(1, 'runs'));
});
test('looks only inside the scene, and says what the scene does say', () => {
  assert.throws(() => clock.when(1, 'the end'), /never says "the end".*It runs again/);
  assert.throws(() => clock.when(3, 'x'), /no scene 3/);
});
test('works in other languages', () => {
  const t = draftTiming(readScript('# 1\nचाय बहुत गरम है।\n'));
  assert.equal(makeClock(t).when(1, 'गरम है'), t.words[2].start);
});
test('captions keep every word in order and never cross a scene', () => {
  const g = captionGroups(timing);
  assert.deepEqual(g.flatMap((x) => x.words.map((w) => w.word)), timing.words.map((w) => w.word));
  const two = timing.scenes[1].start;
  assert.ok(g.every((x) => x.words.every((w) => w.start >= two) || x.words.every((w) => w.start < two)));
});
test('a good plan has no problems', () => assert.deepEqual(plan(title(1), title(2, { on: 'end' })), []));
test('reports every mistake together', () => {
  const p = plan(title(1, { on: 'bananas' }), { scene: 2, type: 'list', items: [{ text: 'One' }] }, { scene: 2, type: 'dance' }, title(9)).join('\n');
  for (const m of [/bananas/, /needs 2 to 5/, /items 1 needs "on"/, /no such shot/, /scenes 1 to 2/]) assert.match(p, m);
});
test('notices a scene with nothing to show', () => assert.match(plan(title(1)).join(), /Scene 2 has no shot/));
test('text that is too long to read is refused', () => assert.match(plan(title(1, { text: 'x'.repeat(60) }), title(2)).join(), /Keep it to 34/));
test('the example uses every ready-made shot', () => {
  const at = new URL('../example/', import.meta.url), reel = JSON.parse(fs.readFileSync(new URL('reel.json', at)));
  const out = planShots(reel, makeClock(draftTiming(readScript(fs.readFileSync(new URL('script.md', at), 'utf8')))));
  assert.deepEqual(out.problems, []);
  assert.deepEqual([...new Set(reel.shots.map((s) => s.type))].sort(), Object.keys(SHOTS).sort());
});
