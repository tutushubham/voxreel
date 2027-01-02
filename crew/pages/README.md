# Pages

One file per page. Every bot reads the file of the page named in `brief.md`, and it decides the goal, length, voice
and look. To add a page, copy a file and change it. Nothing else needs to change.

- `longest_seconds` is enforced: `python3 crew/check_script.py <script> --page <name>`.
- `instagram` and `youtube` are the accounts. A reel never goes to another page's account.
- `voice_is_a_copy` decides Instagram's AI label.
- `style_guide` points to a private file, if there is one.

`life.json` follows the study of the page's 18 newest reels, where 10 to 18 seconds did best.

## What a reel can start from

`brief.md` names the source and its kind. The fact-checker handles each kind like this:

| Kind | Where the facts come from |
| --- | --- |
| Article | Its own sentences, plus web checks of anything about the outside world |
| Topic | Web research. Each fact needs a reliable source, and a surprising one needs two that don't copy each other |
| Video or talk | Its words, written out with the time each was said |
| The author's clips | Only what the clip shows. Ask the author for places, dates and names. Never guess them |
