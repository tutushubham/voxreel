# Posting

Sends a finished reel to Instagram and YouTube. It refuses to post without the author's yes.

`out/<reel>/final/` needs:

| File | What it is |
| --- | --- |
| `video.mp4`, `cover.jpg`, `checks.json` | Made by the film step. `checks.json` must say `"passed": true`, with the `video_sha256` of this exact video |
| `caption.txt` | Used on both Instagram and YouTube |
| `post.json` | Where it goes, as below |

```json
{
  "page": "@instagram_page",
  "channel": "@youtube_channel",
  "title": "YouTube title, up to 100 characters",
  "tags": ["optional", "youtube tags"],
  "voice_is_a_copy": true
}
```

## Steps

```bash
python3 posting/post.py check out/<reel>/final      # makes the copy to post and lists any problem
# Stop. Show the author the video, cover, caption and both places. Wait for a yes.
python3 posting/post.py approve out/<reel>/final --words "their exact words" --on instagram youtube
python3 posting/post.py post out/<reel>/final youtube
python3 posting/post.py post out/<reel>/final instagram
```

`post ... youtube --private` uploads a test that nobody else can see. `whoami` tests the keys and posts nothing.

## The calendar

Keep a private folder with two files, outside this public repo. Each reel's own folder sits beside it.

```text
content/list.csv         reel,title,not_before,source   (in posting order)
content/settings.json    {"days": ["wed", "sun"], "time": "20:00", "zone": "Asia/Kolkata"}
reel-1/final/            the reel's files, as above
```

`source` can be an article, a topic or a video. `not_before` is optional, and keeps a reel from going out before its article.

```bash
python3 posting/plan.py show content/list.csv   # each reel's day and state, and what is late
python3 posting/plan.py due content/list.csv    # posts today's approved reel, if its time has come
```

`due` is for a timer that runs on each posting day. It posts the first approved reel in the list, and at most one reel a
day. Without an approved reel it posts nothing and says so. If a reel is late, the others move up.

8 pm is a starting point. Buffer's figures favour the evening for
[Shorts on Wednesday and Sunday](https://buffer.com/library/best-time-to-post-on-youtube/) and for
[Instagram on Sunday](https://buffer.com/resources/when-is-the-best-time-to-post-on-instagram). On Wednesday,
Instagram does best at noon, with 6 pm next. Change it once the page has its own results.

## What it guards against

- **No yes, no post.** The yes covers those exact files and places. Changing anything cancels it. Only run
  `approve` after the author really said yes to that post. The tool can't tell if the words are true.
- **Wrong page.** It asks Instagram and YouTube whose key it has, and stops if it isn't the page in `post.json`.
- **Posting twice.** `posted.json` remembers the post's id, link and time. Keep the folder somewhere lasting, because
  losing that file loses the protection. In the cloud project, post from a copy in the project files. After a half-finished try, it asks for a look at the page first.

## Good to know

- Instagram fetches the video from a public link, so the video and cover go on the `post-media` branch of this
  public repo just before posting. The branch is emptied afterwards, but GitHub may keep the files reachable
  by their exact address for a while. Nothing goes there before the author's yes.
- It hasn't been run against real accounts yet. The first real post will show whether Instagram accepts that link.
- The Instagram key lasts 60 days. Make a new one the same way before then.

Setting up the accounts: [SETUP.md](SETUP.md). Tests: `python3 -m pytest posting`.
