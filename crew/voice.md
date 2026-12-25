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
