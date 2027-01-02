# Scorekeeper

Keeps real numbers for every reel, and uses them to keep or undo each change to the pipeline.
A number nobody measured shows as "not recorded". It is never filled in with a guess or a zero.

The numbers live outside this public repo: in `/mnt/project-files/metrics/` when that folder exists,
otherwise in `reels/_metrics/`. Set `REEL_METRICS` to choose another place.

## What is measured, and where it comes from

| Number | Source |
| --- | --- |
| Cost and tokens | Claude's own usage record, read at the start and the end of a step. An estimate at list prices, not a bill |
| Working minutes | The clock, switched off while waiting for the author |
| Length, size, frames per second, final checks | The video file and its `checks.json` |
| Accepted, redos | The author's own words |
| Critic's score | An AI's opinion, and labelled as one |
| Views, likes, saves, shares, watch time, early skips, new followers | Instagram and YouTube, for posts listed in `posted.json` |
| Ad clicks | Not connected yet |

## Measuring a step

There are four steps: `script`, `voice`, `video` and `post`. Each ends where the author is asked for a yes.

1. **First thing in a reply**, call `get_session` and pass its whole answer, unchanged, to `mark <reel> <step> start`.
2. `clock <reel> <step> on` when work begins, and `off` just before replying.
3. **First thing in the next reply**, do the same with `mark <reel> <step> end`.

The usage record only updates when Claude finishes a reply. A reading taken in the middle of one is out of
date, so the tool refuses an end reading that hasn't moved since the start. It also refuses totals that go down, and two
open steps in one chat, because both would be charged for the same work.

## Viewers

`audience <reel> out/<reel>/final` takes the readings for days 3, 7 and 28. Run it once a day.
Instagram only tells the total so far, so a reading counts only within two days of its day. YouTube can
look back, but needs about three days to fill in its numbers.

## The loop

1. After a reel, record at most three changes, each with one number to hit:
   `change <reel> "Hand the video to one bot" --metric cost_usd:video --target 10`
2. Make the next reel with the change.
3. `judge <number> <next reel>` says **keep**, **undo** or **waiting**.

A change is undone if its number didn't improve, the video failed its checks, the author didn't accept it, or
the author asked for more redos than before. It waits if something wasn't measured, or if the two reels didn't
have the same steps measured. Views jump around, so a change judged by viewers waits for eight posts
before it and eight after, and compares the middle values.

Two changes can't be judged by the same number at once. If three changes touch the same step, the numbers can't
say which one helped, so pick changes in different steps.

`board scoreboard.html` writes the page that compares every reel.

Tests: `pytest metrics`. They never contact Instagram or YouTube.

## Sources

[Instagram's numbers](https://developers.facebook.com/documentation/instagram-platform/reference/instagram-media/insights),
[YouTube's numbers](https://developers.google.com/youtube/analytics/metrics),
both checked on 2 January 2027.
