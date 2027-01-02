#!/usr/bin/env node
// One command for every reel's film:  node film/reel.mjs <command> <reel folder>
// See film/README.md.
import fs from 'node:fs'; import http from 'node:http'; import path from 'node:path'; import os from 'node:os'; import crypto from 'node:crypto';
import { spawn } from 'node:child_process'; import { createRequire } from 'node:module'; import { fileURLToPath, pathToFileURL } from 'node:url';
import { makeClock, readScript, draftTiming } from './time.js'; import { planShots } from './plan.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), FPS = 60, CHUNK = FPS * 5;
const COMMANDS = ['plan', 'sheet', 'sound', 'film', 'cover', 'check', 'all'];
const stop = (m) => { console.error(m); process.exit(1); };
const [command, folder, ...rest] = process.argv.slice(2);
if (!COMMANDS.includes(command) || !folder) stop(`Use: node film/reel.mjs <${COMMANDS.join('|')}> <reel folder> [options]`);
const option = (n) => { const i = rest.indexOf(`--${n}`); return i < 0 ? undefined : rest[i + 1]; };

const DIR = path.resolve(folder), NAME = path.basename(DIR);
if (!fs.existsSync(path.join(DIR, 'reel.json'))) stop(`There is no reel.json in ${DIR}`);
let reel; try { reel = JSON.parse(fs.readFileSync(path.join(DIR, 'reel.json'), 'utf8')); } catch (e) { stop(`reel.json can't be read: ${e.message}`); }
// A page's own settings, such as its longest reel, live in crew/pages/<page>.json.
let page = {};
if (reel.page) { const f = path.join(ROOT, 'crew/pages', `${reel.page}.json`); if (!/^[a-z0-9-]+$/.test(reel.page) || !fs.existsSync(f)) stop(`There is no page called "${reel.page}" in crew/pages/.`); page = JSON.parse(fs.readFileSync(f, 'utf8')); }
if (!/^[a-z0-9-]+$/.test(reel.look ?? '') || !fs.existsSync(path.join(ROOT, 'crew/looks', reel.look, 'look.js'))) stop(`reel.json needs a "look" that has a look.js. These do: ${fs.readdirSync(path.join(ROOT, 'crew/looks')).filter((d) => fs.existsSync(path.join(ROOT, 'crew/looks', d, 'look.js'))).join(', ')}`);

// The voice folder holds narration.wav and timings.json. Without it, timing is guessed from the script.
const VOICE = reel.voice && path.resolve(ROOT, reel.voice), OUT = path.join(ROOT, 'out', NAME), WORK = path.join(OUT, 'work'), FINAL = path.join(OUT, 'final');
if (VOICE && !fs.existsSync(path.join(VOICE, 'timings.json'))) stop(`${VOICE} has no timings.json. Run pipeline/2-align.py first, or remove "voice" to plan with guessed timing.`);
const timing = VOICE ? JSON.parse(fs.readFileSync(path.join(VOICE, 'timings.json'), 'utf8')) : draftTiming(readScript(fs.readFileSync(path.join(DIR, 'script.md'), 'utf8')));
fs.mkdirSync(WORK, { recursive: true }); fs.writeFileSync(path.join(WORK, 'timing.json'), JSON.stringify(timing));
const needVoice = () => { if (!VOICE || !fs.existsSync(path.join(VOICE, 'narration.wav'))) stop('This step needs the recorded voice. Set "voice" in reel.json to the folder with narration.wav and timings.json.'); };

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.woff2': 'font/woff2' };
const inside = (base, p) => { const f = path.resolve(base, `.${path.posix.normalize(`/${p}`)}`); return f.startsWith(base + path.sep) ? f : null; };
const serve = () => new Promise((ok) => {
  const s = http.createServer((q, r) => {
    const u = decodeURIComponent(q.url.split('?')[0]);
    const f = u === '/@timing' ? path.join(WORK, 'timing.json') : u.startsWith('/@reel/') ? inside(DIR, u.slice(7)) : /^\/(film|crew\/looks)\//.test(u) ? inside(ROOT, u) : null;
    if (!f || !fs.existsSync(f) || !fs.statSync(f).isFile()) { r.statusCode = 404; return r.end(); }
    r.setHeader('content-type', u === '/@timing' ? 'application/json' : TYPES[path.extname(f)] ?? 'application/octet-stream'); fs.createReadStream(f).pipe(r);
  }).listen(0, '127.0.0.1', () => ok(s));
});
async function open(server) {
  let chromium; const require = createRequire(import.meta.url);
  try { ({ chromium } = require('playwright')); } catch { stop('Playwright is missing. Run: npm install -g playwright && npx playwright install chromium'); }
  const b = await chromium.launch({ executablePath: process.env.CHROME_PATH || undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } }); const errors = []; p.on('pageerror', (e) => errors.push(e.message));
  await p.goto(`http://127.0.0.1:${server.address().port}/film/stage.html`);
  await p.waitForFunction('window.seek||window.FAILED', null, { timeout: 60000 }).catch(() => { throw Error(errors.join('\n') || 'The page never got ready.'); });
  const failed = await p.evaluate('window.FAILED'); if (failed) { await b.close(); throw Error(failed); }
  return { b, p, errors };
}
const run = (cmd, args) => new Promise((ok, no) => { const c = spawn(cmd, args, { cwd: ROOT, stdio: 'inherit' }); c.on('error', no); c.on('close', (k) => (k ? no(Error(`${path.basename(cmd)} ${path.basename(args[0] ?? '')} stopped with code ${k}`)) : ok())); });
const python = () => process.env.PYTHON || (fs.existsSync(path.join(ROOT, '.venv/bin/python')) ? path.join(ROOT, '.venv/bin/python') : 'python3');
const workers = Math.max(1, +(option('workers') ?? Math.min(4, os.cpus().length)));

async function plan(server) {
  const { problems, shots } = planShots(reel, makeClock(timing));
  if (problems.length) stop(`Fix these in reel.json:\n- ${problems.join('\n- ')}`);
  const { b, p } = await open(server), info = await p.evaluate('window.INFO'), more = await p.evaluate('window.problems()');
  await b.close();
  if (more.length) stop(`Fix these:\n- ${more.join('\n- ')}`);
  fs.writeFileSync(path.join(WORK, 'cues.json'), JSON.stringify(info.cues));
  fs.writeFileSync(path.join(WORK, 'info.json'), JSON.stringify({ length: info.length, cuts: info.cuts }));
  console.log(`Plan is fine: ${shots.length || info.cuts.length} shots, ${info.length.toFixed(1)}s${timing.draft ? ' (guessed, no voice yet)' : ''}.`);
  return info;
}

async function sheet(server, info) {
  // By default, one picture just before the end of every shot, when everything has arrived.
  const asked = rest.filter((x) => /^\d+(\.\d+)?$/.test(x)).map(Number);
  const times = asked.length ? asked : info.cuts.map((c, i) => Math.max(c, (info.cuts[i + 1] ?? info.length) - 0.3));
  const dir = path.join(WORK, 'stills'); fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  const todo = times.map((t, i) => [i, t]);
  await Promise.all(Array.from({ length: Math.min(workers, times.length) }, async () => {
    const { b, p } = await open(server); let n;
    while ((n = todo.shift())) { await p.evaluate((t) => void window.seek(t), n[1]); await p.screenshot({ path: path.join(dir, `${String(n[0]).padStart(3, '0')}.jpg`), type: 'jpeg', quality: 85 }); }
    await b.close();
  }));
  const files = times.map((_, i) => path.join(dir, `${String(i).padStart(3, '0')}.jpg`)), cols = Math.min(6, files.length), out = path.join(OUT, 'sheet.jpg');
  const f = files.map((_, i) => `[${i}]scale=330:-1,drawtext=text='${times[i].toFixed(1)}':x=6:y=6:fontsize=24:box=1[v${i}]`).join(';');
  const join = files.length === 1 ? '[v0]null' : `${files.map((_, i) => `[v${i}]`).join('')}xstack=inputs=${files.length}:fill=black:layout=${files.map((_, i) => `${(i % cols) * 330}_${Math.floor(i / cols) * 587}`).join('|')}`;
  await run('ffmpeg', ['-y', '-loglevel', 'error', ...files.flatMap((x) => ['-i', x]), '-filter_complex', `${f};${join}`, '-frames:v', '1', out]);
  console.log(`Look at every picture in ${path.relative(ROOT, out)}`);
}

// Changing anything the picture depends on makes the filmed pieces out of date.
function fingerprint() {
  const h = crypto.createHash('sha256');
  const add = (d, deep) => fs.readdirSync(d, { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1)).forEach((e) => { const f = path.join(d, e.name); if (e.isDirectory()) { if (deep) add(f, deep); } else if (/\.(js|html|woff2|png)$/.test(e.name)) h.update(e.name).update(fs.readFileSync(f)); });
  add(path.join(ROOT, 'film')); add(path.join(ROOT, 'crew/looks', reel.look), true); add(DIR, false);
  const { cover, music, voice, ...picture } = reel; h.update(JSON.stringify(picture)).update(JSON.stringify(timing));
  return h.digest('hex');
}
async function film(server, info) {
  needVoice();
  const dir = path.join(WORK, 'pieces'), keyFile = path.join(dir, 'key'), key = fingerprint(), frames = Math.round(info.length * FPS), count = Math.ceil(frames / CHUNK);
  const same = fs.existsSync(keyFile) && fs.readFileSync(keyFile, 'utf8') === key, only = option('seconds')?.split('-').map(Number);
  if (only && !(only.length === 2 && only[0] < only[1])) stop('Use --seconds 20-35');
  const piece = (i) => path.join(dir, `${String(i).padStart(3, '0')}.mp4`);
  fs.mkdirSync(dir, { recursive: true });
  if (!same && !only) fs.readdirSync(dir).forEach((f) => fs.rmSync(path.join(dir, f)));
  const todo = [...Array(count).keys()].filter((i) => (only && i * CHUNK < only[1] * FPS && (i + 1) * CHUNK > only[0] * FPS) || !fs.existsSync(piece(i)));
  if (!only) fs.writeFileSync(keyFile, key);
  console.log(todo.length ? `Filming ${todo.length} of ${count} pieces, ${workers} at a time.` : 'Nothing changed, so the filmed pieces are used again.');
  const began = Date.now(), total = todo.length; let done = 0;
  await Promise.all(Array.from({ length: Math.min(workers, todo.length) }, async () => {
    const { b, p, errors } = await open(server); let i;
    while ((i = todo.shift()) !== undefined) {
      const from = i * CHUNK, to = Math.min(frames, from + CHUNK), tmp = `${piece(i)}.part`;
      const f = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-crf', '16', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-threads', '1', '-video_track_timescale', '15360', '-f', 'mp4', tmp], { stdio: ['pipe', 'inherit', 'inherit'] });
      const closed = new Promise((ok, no) => f.on('close', (k) => (k ? no(Error(`FFmpeg stopped with code ${k}`)) : ok())));
      for (let n = from; n < to; n++) { await p.evaluate((t) => void window.seek(t), n / FPS); if (!f.stdin.write(await p.screenshot({ type: 'jpeg', quality: 95 }))) await new Promise((ok) => f.stdin.once('drain', ok)); }
      f.stdin.end(); await closed; if (errors.length) throw Error(errors.join('\n')); fs.renameSync(tmp, piece(i));
      done += 1; console.log(`  ${done}/${total} pieces, ${Math.round((Date.now() - began) / 1000)}s`);
    }
    await b.close();
  }));
  fs.writeFileSync(path.join(dir, 'list.txt'), [...Array(count).keys()].map((i) => `file '${path.basename(piece(i))}'`).join('\n'));
  await run('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', path.join(dir, 'list.txt'), '-c', 'copy', path.join(WORK, 'picture.mp4')]);
}
const sound = () => { needVoice(); return run(python(), ['film/sound.py', '--timing', path.join(WORK, 'timing.json'), '--voice', path.join(VOICE, 'narration.wav'), '--cues', path.join(WORK, 'cues.json'), '--reel', path.join(DIR, 'reel.json'), '--length', String(JSON.parse(fs.readFileSync(path.join(WORK, 'info.json'))).length), '--out', path.join(WORK, 'mix.wav')]); };
async function cover(server) {
  const { b, p } = await open(server); fs.mkdirSync(FINAL, { recursive: true });
  try { await p.evaluate(() => window.cover()); } catch (e) { stop(e.message.split('\n')[0].replace(/^.*Error: /, '')); }
  await p.screenshot({ path: path.join(FINAL, 'cover.jpg'), type: 'jpeg', quality: 90 }); await b.close(); console.log(`Cover: out/${NAME}/final/cover.jpg`);
}
async function join() {
  fs.mkdirSync(FINAL, { recursive: true });
  // 128 kbps and no edit lists, with the index at the front, is what Instagram asks for.
  await run('ffmpeg', ['-y', '-loglevel', 'error', '-i', path.join(WORK, 'picture.mp4'), '-i', path.join(WORK, 'mix.wav'), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-shortest', '-use_editlist', '0', '-movflags', '+faststart', path.join(FINAL, 'video.mp4')]);
}
const check = () => run(python(), ['film/check.py', FINAL, '--timing', path.join(WORK, 'timing.json'), '--voice', path.join(VOICE ?? '', 'narration.wav'), ...(page.longest_seconds ? ['--longest', String(page.longest_seconds)] : [])]);

const server = await serve();
try {
  if (command === 'check') { needVoice(); await check(); } else {
    if (command === 'film' || command === 'all' || command === 'sound') needVoice();
    const info = await plan(server);
    if (command === 'sheet') await sheet(server, info);
    if (command === 'cover') await cover(server);
    if (command === 'sound') await sound();
    if (command === 'film') { await sound(); await film(server, info); await join(); }
    if (command === 'all') { await sound(); await film(server, info); await join(); await cover(server); await sheet(server, info); await check(); }
  }
} catch (e) { console.error(e.message); process.exitCode = 1; } finally { server.close(); }
