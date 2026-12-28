# Borrowed writing tools

Copied unchanged from [instagram-agent-skill](https://github.com/Jakeschincariol/instagram-agent-skill)
at commit d03c56b, by Jake Schincariol, MIT licence (see `LICENSE`).
They run offline and send nothing anywhere.

| Tool | Used by | What it is good for |
| --- | --- | --- |
| `ig-reel/hookscore.py` | Hook writer (optional) | Throwing out weak openings. It can't pick a winner: its author measured that as close to a coin flip |
| `ig-reel/hooks.json` | Hook writer (optional) | 26 opening styles, each with a common mistake to avoid |
| `ig-viral/swipe.py` | Trend researcher | Ranking reels by how far each beat its own account's usual views |
| `ig-caption/caption.py` | Post writer | Showing the part of a caption people see before "more" |
| `ig-human/slop.json` | `crew/check_script.py` | A list of overused AI-sounding phrases |

Left out on purpose: its advice to keep reels to 15 to 45 seconds, and its script timer.
Our reels are full explanations, so `crew/check_script.py` times them at the author's own pace.
