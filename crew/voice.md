# Voice settings

The author chose version 2 on 25 December 2026. `pipeline/1-narrate.py` uses it by default.

| Setting | Value |
| --- | --- |
| cfg_weight | 0.5 (0 crashes Chatterbox) |
| exaggeration | 0.35 |
| temperature | 0.55 |
| takes | up to 3 for each scene, until a listener hears every word right |

If a word keeps coming out wrong, add a spelling that sounds right to
`pipeline/respellings.json`. Example: "files" is spoken from "fyles". Captions
still show the real word.

## Pace

Measured on 28 December 2026 from finished narration, pauses included.

| Narration | Words a minute |
| --- | --- |
| First recordings | 144 and 153 |
| Reel 1, story version (54 s) | 171 |
| Reel 1, full explanation (2:54) | 203, after pauses were cut to 0.29 seconds or less |

`docs/WRITING-SCRIPTS.md` suggests 110 to 140 for explanations, so 203 is fast. The author
has not yet said which pace they want. `crew/check_script.py` treats 171 as easy and 203 as the limit.
