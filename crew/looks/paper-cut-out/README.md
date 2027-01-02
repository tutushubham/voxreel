# Paper cut-out kit

`art.js` draws rough-cut paper shapes, a robot and people with moods, a bug,
stamps and sheets. Reuse the kit, but give each reel its own story, places,
colours and characters.

`look.js` draws the shared shots with this kit. See [film/README.md](../../../film/README.md).

- Characters move about 12 times a second, like stop motion. The camera moves at 60.
- Leave the bottom of the frame quiet, because apps cover it with buttons.
- Set starting poses straight away as well as on the timeline, or the first frame is wrong.
- Moving, scaling and turning one part together needs `smoothOrigin: false`, or it drifts.

`kit.js` adds explainer parts: numbered step tags, cards, arrows, icons, and
ways to make them appear on a spoken word. Load it after `art.js`. It needs
`window.TIMING`, made from the aligned words. Sounds asked for with `snd()` are
listed in `window.CUES`, so the sound follows the picture.
