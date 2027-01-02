---
name: make-reel
description: Turn one article into a finished vertical reel with the film crew. Use when asked to make, continue or redo a reel.
---

# Make a reel

Read `crew/handoff.md` before handing out jobs. Each role has a sheet in `.claude/agents/`, and one
bot can do several small roles in one run. Finish a line before starting the next.

Measure each step as `metrics/README.md` says: a usage reading first thing in the reply that starts
the step, and another first thing in a later reply once it is done.

1. Create `reels/<nn-slug>/`. Read `crew/lessons.md`.
2. **Plan:** fact-checker + trend-researcher, then director, then producer
3. **Write:** hook-writer, then scriptwriter, then audience-critic. The critic explains the script back without the article, and says scene by scene whether they would keep watching. Fix every gap and every dull stretch before recording the voice
4. **Stop. The author approves the opening and the script.** Show the three best openings. Record and animate nothing before that. `python3 crew/check_script.py <script.md>` must say "Ready to record" first.
5. **Design:** voice-artist + art-director, then storyboard-artist, then cinematographer
6. **Make:** animator + sound-designer + caption-designer (+ 3d-artist if needed), then editor
   Use the shared parts in `film/README.md`: a plan in `reel.json`, then `node film/reel.mjs all reels/<reel>`
7. **Check:** `out/<reel>/final/checks.json` must say `"passed": true`. Then quality-checker + audience-critic. Send each problem to the role that can fix it.
8. **Package:** post-writer
9. **Stop. The author approves the reel and its caption.** Post nothing before that.
10. **Learn:** efficiency-coach

After every role finishes, log what it used:

```bash
python3 crew/log.py add <reel> <role> --tokens N --tools N --seconds N --redos N --score N
```

Take tokens, tool calls and time from the agent's own usage report. If a number
is missing, leave it out. Never estimate one.

Compare with the last reel:

```bash
python3 crew/log.py report <reel> --against <last-reel>
```
