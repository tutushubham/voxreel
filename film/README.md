# Shared film parts

Turns an approved script and its recorded voice into a finished reel. Every reel, on any topic,
uses the same scenes, captions, sound, cover and checks. Only the plan changes.

```bash
node film/reel.mjs sheet film/example   # try it: draws the example, no voice needed
```

## Make a reel

1. Put `script.md` in `reels/<reel>/`, with one `# Scene` heading for each scene.
2. Write `reels/<reel>/reel.json`, the plan. Copy `film/example/reel.json` to start.
3. `node film/reel.mjs sheet reels/<reel>` draws one picture per shot in `out/<reel>/sheet.jpg`. Until there is a voice, the timing is guessed from the script.
4. Record the voice and time its words (`pipeline/1-narrate.py`, then `pipeline/2-align.py`). Set `"voice"` to that folder.
5. `node film/reel.mjs all reels/<reel>` films it, mixes the sound, makes the cover and checks the result.
6. Look at `sheet.jpg` again and watch the video once. The checks can't judge how it looks.

The result is `out/<reel>/final/`: `video.mp4`, `cover.jpg` and `checks.json`. Don't post anything
unless `checks.json` says `"passed": true`.

| Command | What it does |
| --- | --- |
| `plan` | Checks the plan and lists every mistake at once |
| `sheet [seconds ...]` | Draws one picture per shot, or at the times you give |
| `sound`, `film`, `cover`, `check` | One part only |
| `film --seconds 20-35` | Films only the 5 second pieces that touch those seconds |
| `all` | Everything. Filmed pieces are used again if nothing in the picture changed |

`--workers 2` uses fewer browsers at once. It needs Playwright, FFmpeg and the repo's Python packages.
Set `CHROME_PATH` to use an installed Chrome.

## The plan

```json
{
  "look": "clay-kitchen",
  "voice": "out/my-reel",
  "character": { "kind": "person" },
  "hot": ["words", "to", "colour"],
  "music": { "style": "marimba", "moods": { "3": "dark" } },
  "cover": { "at": 4.2, "lines": ["SIX WORDS", "*AT MOST*"] },
  "shots": [{ "scene": 1, "type": "title", "text": "Hello", "on": "words in the script" }]
}
```

`on` is a phrase spoken in that scene, and the thing appears when it is said. So the pictures follow
the voice if it is recorded again. If the phrase is no longer in the script, `plan` tells you.
`nth` picks a repeat: 0 is the first. `from` starts a shot partway through a scene.

| Shot | Use it for | Needs |
| --- | --- | --- |
| `title` | A big statement | `text` |
| `number` | One number that matters | `value`, `label` |
| `list` | Points, or a checklist | `items` with `text` and `on`, optional `title`, and `mark`: yes or no |
| `compare` | Two choices | `left` and `right` with `title`, optional `text`, `winner` and `on` |
| `flow` | Steps in order | `steps` with `text` and `on`, optional `stopAt` for the step that fails |
| `stamp` | A verdict | `card`, `stamp`, optional `text`, and `good`: false for a red one |
| `talk` | A character speaking | `lines` with `text` and `on`, optional `who`: 2 and `mood` |

Any shot can also have a `colour`, a `mood` (happy, flat, surprised or sad) and its own `character`.
Music styles are `marimba`, `pluck` and `none`. Moods are `bright`, `dark` and `quiet`.
Add `"progress": true` for a progress bar. `"page": "tech"` uses that page's longest length from `crew/pages/`.

## When a reel needs its own scenes

Ready-made shots alone make reels look alike. For a special moment, set `"scenes": "scenes.js"` and export
one function. It replaces `shots`, and the captions, sound, cover and checks stay shared. In the clay look
it is given the kit and `set` (a new shot), `cam` (move the camera) and `W(scene, 'phrase')` (when it is said).
In the paper look it returns a list of `{ art, anim }`. If another reel could use the
result, move it into the look as a new shot.

## Add a look

Make `crew/looks/<name>/look.js`. It exports `fonts`, `captions`, `cover` and `start()`, which draws the seven
shots and returns `{ cues, cuts, draw(t), problems() }`. `draw(t)` must work from the time alone, because pieces are filmed out of order.

## Tests

```bash
node --test "film/tests/*.test.mjs"
python -m pytest film/tests
```

three.js in `vendor/` is under the MIT licence. The music and sound effects are made from scratch in `sound.py`.
