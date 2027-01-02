# Voice settings

The author chose these on 29 December 2026, after the older, steadier settings (0.5, 0.35, 0.55)
sounded robotic in reel 2. `pipeline/1-narrate.py` uses them by default.

| Setting | Value |
| --- | --- |
| cfg_weight | 0.4 (0 crashes Chatterbox) |
| exaggeration | 0.5 |
| temperature | 0.75 |
| takes | up to 3 for each scene, until a listener hears every word right |

If a word keeps coming out wrong, add a spelling that sounds right to
`pipeline/respellings.json`. Example: "files" is spoken from "fyles". Captions
still show the real word.

## Keep it natural

- Join short sentences with commas. A row of tiny sentences falls the same way each time and sounds robotic.
- Don't cut every pause to one length. `pipeline/natural_pauses.py` shrinks long pauses but keeps them longer than short ones.
- Aim for about 560 words in a 3 minute reel.
- If two takes each have one bad sentence, `pipeline/join_takes.py` joins the good ones in the pause between sentences.
- Send the author a short sample before filming.

## Pace

Measured from finished narration, pauses included.

| Narration | Words a minute |
| --- | --- |
| First recordings | 144 and 153 |
| Reel 1, story version (54 s) | 171 |
| Reel 1, full explanation (2:54) | 203, after pauses were cut to 0.29 seconds or less |
| Reel 2, second version | 195 |

`docs/WRITING-SCRIPTS.md` suggests 110 to 140 for explanations, so 203 is fast.
`crew/check_script.py` treats 171 as easy and 203 as the limit.
