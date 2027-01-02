# Posting

Sends a finished reel to Instagram and YouTube. It refuses to post without the author's yes.

`out/<reel>/final/` needs:

| File | What it is |
| --- | --- |
| `video.mp4`, `cover.jpg`, `checks.json` | Made by the film step. `checks.json` must say `"passed": true` |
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
