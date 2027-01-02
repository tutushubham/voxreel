# The film crew

Nineteen roles make each reel. Every role has one job, one instruction sheet
in `.claude/agents/`, and one scorecard.

| Group | Role | What it does |
| --- | --- | --- |
| Plan | Director | Runs a whole reel: decides the story angle and settles disagreements between roles. |
| Plan | Producer | Sets the schedule and token budget for a reel, and records what each role used. |
| Plan | Trend researcher | Finds current web evidence for hooks, styles and sounds before any creative choice. |
| Plan | Fact-checker | Turns the article into a checked fact sheet, and later checks the script and the finished words on screen. |
| Write | Scriptwriter | Writes the spoken words for a reel. |
| Write | Hook writer | Writes and tests the first seven seconds. |
| Write | Voice artist | Makes the narration in the author's cloned voice. |
| Design | Art director | Chooses the fonts, colours and textures for a reel. |
| Design | Storyboard artist | Plans what the viewer sees for every line of the script. |
| Design | Cinematographer | Plans framing, depth and camera movement. |
| Make | Animator | Builds the moving pictures with HyperFrames and GSAP. |
| Make | 3D artist | Makes one 3D shot, only when the storyboard asks for it. |
| Make | Caption designer | Places and styles the captions. |
| Make | Sound designer | Adds music and sound effects. |
| Make | Editor | Joins everything into the finished reel. |
| Share | Post writer | Writes the caption, cover words, hashtags and description. |
| Check | Quality checker | Checks the finished file for mistakes. |
| Check | Audience critic | Judges the script or reel as three real viewers would. Has not seen the plans. |
| Check | Efficiency coach | Turns one reel's numbers into at most three improvements for the next. |

## Files here

- `RULES.md`: the rules every role follows
- `evidence.md`: what web research has shown so far, so nobody searches twice
- `posting.md`: what we know about captions, hashtags and AI labels
- `lessons.md`: what each reel taught us
- `voice.md`: the voice settings in use
- `looks/`: visual styles to start from
- `check_script.py`: checks a script's length, opening and wording before recording
- `templates/author-profile.md`: how the author talks and what is off limits. Fill in a copy at `instagram/voice.md`, which stays private
- `handoff.md`: which jobs go to a bot, which stay in the main chat, and what each costs
- `log.py`: records and compares what each role used
- `../metrics/`: the Scorekeeper's tool. Real cost, quality and viewer numbers for each reel, and whether a change helped

To make a reel, ask Claude to use the `creative-team` skill. Ten bots lead the roles above, and
the skill lists which bot does what. `make-reel` runs the same roles one by one.
