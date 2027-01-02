"""Post a finished reel to Instagram and YouTube, only after the author has said yes.

    python3 posting/post.py check out/<reel>/final
    python3 posting/post.py approve out/<reel>/final --words "yes, post it" --on instagram youtube
    python3 posting/post.py post out/<reel>/final youtube
    python3 posting/post.py whoami

See posting/README.md.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLATFORMS = ("instagram", "youtube")
GRAPH = "https://graph.instagram.com/v25.0"
YOUTUBE = "https://www.googleapis.com"
SHORT_MAX = 180


class Stop(Exception):
    """A reason not to post, in plain words."""


# ---------- talking to the web ----------

def call(method: str, url: str, *, token: str = "", form: dict | None = None, data=None, headers: dict | None = None):
    """Returns (status, headers, parsed body). Errors never include the token."""
    headers = dict(headers or {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    where = f"{method} {url.split('?')[0]}"
    try:
        with urllib.request.urlopen(request, timeout=900) as r:
            status, head, body = r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        raise Stop(f"{where} answered {e.code}: {e.read().decode(errors='replace')[:600]}") from None
    except OSError as e:
        raise Stop(f"{where} failed: {e}") from None
    return status, head, (json.loads(body) if body.strip().startswith(b"{") else body)


def secret(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise Stop(f"{name} isn't set. posting/SETUP.md says where it comes from.")
    return value


# ---------- the finished reel ----------

def _json(path: Path) -> dict:
    if not path.exists():
        raise Stop(f"{path.name} is missing from {path.parent}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise Stop(f"{path.name} can't be read: {e}") from None


def probe(video: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
                         capture_output=True, text=True, check=True).stdout
    info = json.loads(out)
    kinds = {s["codec_type"]: s for s in info["streams"]}
    return {"seconds": float(info["format"]["duration"]), "bytes": int(info["format"]["size"]),
            "video": kinds.get("video", {}), "audio": kinds.get("audio", {})}


def problems(folder: Path) -> list[str]:
    """Everything that would stop this reel, all at once."""
    found = []
    for name in ("video.mp4", "cover.jpg", "caption.txt", "checks.json", "post.json"):
        if not (folder / name).exists():
            found.append(f"{name} is missing")
    if found:
        return found
    checks = _json(folder / "checks.json")
    if checks.get("passed") is not True:
        found.append("checks.json doesn't say the video passed its checks")
    if checks.get("video_sha256") != hashlib.sha256((folder / "video.mp4").read_bytes()).hexdigest():
        found.append("checks.json is about a different video. Run the checks again")
    post = _json(folder / "post.json")
    for key in ("page", "channel", "title"):
        if not str(post.get(key, "")).strip():
            found.append(f'post.json has no "{key}"')
    if not isinstance(post.get("voice_is_a_copy"), bool):
        found.append('post.json must say "voice_is_a_copy": true or false. It decides the AI label')
    title, caption = str(post.get("title", "")), (folder / "caption.txt").read_text(encoding="utf-8").strip()
    if len(title) > 100:
        found.append(f"the YouTube title has {len(title)} characters, and the limit is 100")
    if re.search("[<>]", title + caption):
        found.append("YouTube doesn't allow < or > in the title or caption")
    if not caption:
        found.append("caption.txt is empty")
    if len(caption) > 2200:
        found.append(f"the caption has {len(caption)} characters, and Instagram's limit is 2,200")
    tags = re.findall(r"#\w+", caption)
    if len(tags) > 5:
        found.append(f"the caption has {len(tags)} hashtags, and Instagram's limit is 5")
    if (folder / "cover.jpg").stat().st_size > 8_000_000:
        found.append("the cover is over Instagram's 8 MB limit")
    v = probe(folder / "video.mp4")
    picture = v["video"]
    if not 3 <= v["seconds"] <= SHORT_MAX:
        found.append(f"the video is {v['seconds']:.0f} seconds, and it must be 3 to {SHORT_MAX} to be a Short")
    if picture.get("width", 1) * 16 != picture.get("height", 1) * 9:
        found.append(f"the video is {picture.get('width')} by {picture.get('height')}, not 9:16")
    if picture.get("codec_name") not in ("h264", "hevc") or picture.get("pix_fmt") != "yuv420p":
        found.append("the picture must be H.264 or HEVC in yuv420p")
    if v["audio"].get("codec_name") != "aac":
        found.append("the sound must be AAC")
    return found


def prepare(folder: Path) -> Path:
    """Instagram wants 128 kbps sound and the index at the front. The picture isn't re-encoded."""
    source, ready = folder / "video.mp4", folder / "video-to-post.mp4"
    if ready.exists() and ready.stat().st_mtime > source.stat().st_mtime:
        return ready
    part = folder / "preparing.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-use_editlist", "0", "-movflags", "+faststart",
                    str(part)], check=True)
    if part.stat().st_size > 95_000_000:
        part.unlink()
        raise Stop("The video is over 95 MB, which is too big for the temporary public link Instagram needs")
    part.replace(ready)
    return ready


def fingerprint(folder: Path) -> str:
    h = hashlib.sha256()
    for name in ("video-to-post.mp4", "cover.jpg", "caption.txt", "post.json"):
        h.update(name.encode() + b"\0" + hashlib.sha256((folder / name).read_bytes()).digest())
    return h.hexdigest()


# ---------- the author's yes ----------

def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def check(folder: Path) -> dict:
    found = problems(folder)
    if found:
        raise Stop("Not ready:\n" + "\n".join(f"- {p}" for p in found))
    prepare(folder)
    return _json(folder / "post.json")


def approve(folder: Path, words: str, on: list[str]) -> None:
    """Record a yes the author has already given. It covers exactly these files and places."""
    check(folder)
    if not words.strip():
        raise Stop("Quote the author's own words")
    record = {"words": words.strip(), "on": sorted(set(on)), "files": fingerprint(folder),
              "at": now()}
    (folder / "approval.json").write_text(json.dumps(record, indent=2), encoding="utf-8")


def require_yes(folder: Path, platform: str) -> None:
    if not (folder / "approval.json").exists():
        raise Stop("The author hasn't approved this post")
    yes = _json(folder / "approval.json")
    if platform not in yes.get("on", []):
        raise Stop(f"The author's yes doesn't cover {platform}")
    if yes.get("files") != fingerprint(folder):
        raise Stop("Something changed after the author's yes. Show it again and ask again")


def history(folder: Path) -> dict:
    return _json(folder / "posted.json") if (folder / "posted.json").exists() else {}


def remember(folder: Path, platform: str, **facts) -> None:
    done = history(folder)
    done[platform] = {**done.get(platform, {}), **facts}
    (folder / "posted.json").write_text(json.dumps(done, indent=2), encoding="utf-8")


# ---------- Instagram ----------

def host(files: list[Path], branch: str = "post-media"):
    """Meta fetches the files from a public link, so put them on a temporary branch of this public repo.

    Returns their links and a function that empties the branch again.
    """
    origin = subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", "origin"],
                            capture_output=True, text=True, check=True).stdout.strip()
    repo = re.search(r"([\w.-]+/[\w.-]+?)(?:\.git)?/?$", origin.replace(":", "/")).group(1)

    def push(contents: list[Path]) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                return subprocess.run(["git", "-C", tmp, "-c", "user.name=voxreel", "-c", "user.email=voxreel@localhost",
                                       *args], capture_output=True, text=True, check=True).stdout.strip()
            git("init", "-q")
            for f in contents:
                (Path(tmp) / f.name).write_bytes(f.read_bytes())
            git("add", ".")
            git("commit", "-q", "--allow-empty", "-m", "Temporary files for posting" if contents else "Nothing here now")
            git("push", "-q", "--force", origin, f"HEAD:refs/heads/{branch}")
            return git("rev-parse", "HEAD")

    commit = push(files)
    links = [f"https://raw.githubusercontent.com/{repo}/{commit}/{urllib.parse.quote(f.name)}" for f in files]

    def empty():
        try:
            push([])
        except subprocess.CalledProcessError as e:
            print(f"The temporary files are still on the {branch} branch: {e.stderr}", file=sys.stderr)
    return links, empty


def instagram_account(token: str) -> dict:
    return call("GET", f"{GRAPH}/me?fields=user_id,username,account_type", token=token)[2]


def post_instagram(folder: Path, post: dict, wait: float = 30) -> str:
    token = secret("INSTAGRAM_TOKEN")
    me = instagram_account(token)
    if me["username"].lower() != post["page"].lstrip("@").lower():
        raise Stop(f"This reel is for @{post['page'].lstrip('@')}, but the key belongs to @{me['username']}")
    links, empty = host([folder / "video-to-post.mp4", folder / "cover.jpg"])
    try:
        form = {"media_type": "REELS", "video_url": links[0], "cover_url": links[1], "share_to_feed": "true",
                "caption": (folder / "caption.txt").read_text(encoding="utf-8").strip()}
        if post["voice_is_a_copy"]:
            form["is_ai_generated"] = "true"
        container = call("POST", f"{GRAPH}/{me['user_id']}/media", token=token, form=form)[2]["id"]
        for _ in range(20):
            state = call("GET", f"{GRAPH}/{container}?fields=status_code,status", token=token)[2]
            if state["status_code"] == "FINISHED":
                break
            if state["status_code"] != "IN_PROGRESS":
                raise Stop(f"Instagram couldn't use the video: {state}")
            time.sleep(wait)
        else:
            raise Stop("Instagram was still working on the video after 10 minutes. Nothing was posted")
        remember(folder, "instagram", state="publishing", container=container)
        media = call("POST", f"{GRAPH}/{me['user_id']}/media_publish", token=token, form={"creation_id": container})[2]["id"]
        remember(folder, "instagram", state="posted", id=media, at=now())
    finally:
        empty()
    link = call("GET", f"{GRAPH}/{media}?fields=permalink", token=token)[2].get("permalink", "")
    remember(folder, "instagram", link=link)
    return link


# ---------- YouTube ----------

def youtube_token() -> str:
    form = {"client_id": secret("YOUTUBE_CLIENT_ID"), "client_secret": secret("YOUTUBE_CLIENT_SECRET"),
            "refresh_token": secret("YOUTUBE_REFRESH_TOKEN"), "grant_type": "refresh_token"}
    return call("POST", "https://oauth2.googleapis.com/token", form=form)[2]["access_token"]


def youtube_channel(token: str) -> dict:
    items = call("GET", f"{YOUTUBE}/youtube/v3/channels?part=snippet&mine=true", token=token)[2].get("items", [])
    if not items:
        raise Stop("This Google account has no YouTube channel")
    return {"id": items[0]["id"], "title": items[0]["snippet"]["title"],
            "handle": items[0]["snippet"].get("customUrl", "")}


def post_youtube(folder: Path, post: dict, private: bool = False, wait: float = 15) -> str:
    token = youtube_token()
    channel = youtube_channel(token)
    wanted = post["channel"].lstrip("@").lower()
    if wanted not in (channel["id"].lower(), channel["handle"].lstrip("@").lower()):
        raise Stop(f"This reel is for {post['channel']}, but the key belongs to {channel['handle'] or channel['id']}")
    record = "youtube-test" if private else "youtube"
    video = folder / "video-to-post.mp4"
    size = video.stat().st_size
    # No AI label: YouTube says a copy of your own voice doesn't need one.
    about = {"snippet": {"title": post["title"].strip(), "tags": post.get("tags", []), "categoryId": "28",
                         "description": (folder / "caption.txt").read_text(encoding="utf-8").strip()},
             "status": {"privacyStatus": "private" if private else "public", "selfDeclaredMadeForKids": False}}
    _, head, _ = call("POST", f"{YOUTUBE}/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", token=token,
                      data=json.dumps(about).encode(), headers={"Content-Type": "application/json; charset=UTF-8",
                                                                "X-Upload-Content-Length": str(size),
                                                                "X-Upload-Content-Type": "video/mp4"})
    remember(folder, record, state="publishing")
    with video.open("rb") as f:
        made = call("PUT", head["Location"], token=token, data=f,
                    headers={"Content-Type": "video/mp4", "Content-Length": str(size)})[2]
    link = f"https://www.youtube.com/watch?v={made['id']}"
    seen = made.get("status", {}).get("privacyStatus", "unknown")
    remember(folder, record, state="posted", id=made["id"], link=link, visible=seen, at=now())
    try:
        # A Short only takes a cover once YouTube has finished working on the video.
        for _ in range(40):
            item = call("GET", f"{YOUTUBE}/youtube/v3/videos?part=processingDetails&id={made['id']}", token=token)[2]["items"][0]
            if item["processingDetails"]["processingStatus"] != "processing":
                break
            time.sleep(wait)
        call("POST", f"{YOUTUBE}/upload/youtube/v3/thumbnails/set?videoId={made['id']}", token=token,
             data=(folder / "cover.jpg").read_bytes(), headers={"Content-Type": "image/jpeg"})
    except (Stop, LookupError) as e:
        print(f"The video is up, but the cover wasn't set: {e}", file=sys.stderr)
    return f"{link} ({seen})"


# ---------- commands ----------

def post(folder: Path, platform: str, private: bool = False) -> str:
    if private and platform != "youtube":
        raise Stop("Only YouTube can take a private test")
    details = check(folder)
    require_yes(folder, platform)
    before = None if private else history(folder).get(platform, {}).get("state")
    if before == "posted":
        raise Stop(f"Already posted on {platform}: {history(folder)[platform].get('link')}")
    if before:
        raise Stop(f"An earlier try on {platform} stopped halfway, so it may be up already. Look at the page first. "
                   f'If it isn\'t there, delete "{platform}" from posted.json and post again')
    return post_instagram(folder, details) if platform == "instagram" else post_youtube(folder, details, private)


def whoami() -> bool:
    """Read-only test of the keys."""
    fine = True
    for name, look in (("Instagram", lambda: "@" + instagram_account(secret("INSTAGRAM_TOKEN"))["username"]),
                       ("YouTube", lambda: "{title} {handle}".format(**youtube_channel(youtube_token())))):
        try:
            print(f"{name}: connected to {look()}")
        except Stop as e:
            fine = False
            print(f"{name}: not connected. {e}")
    return fine


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="do", required=True)
    sub.add_parser("whoami")
    for name in ("check", "approve", "post"):
        s = sub.add_parser(name)
        s.add_argument("folder", type=lambda f: Path(f).resolve())
        if name == "approve":
            s.add_argument("--words", required=True, help="the author's own words")
            s.add_argument("--on", nargs="+", choices=PLATFORMS, required=True)
        if name == "post":
            s.add_argument("platform", choices=PLATFORMS)
            s.add_argument("--private", action="store_true", help="YouTube only: a test nobody else can see")
    a = p.parse_args()
    try:
        if a.do == "whoami":
            return 0 if whoami() else 1
        if a.do == "check":
            d = check(a.folder)
            label = "on" if d["voice_is_a_copy"] else "off"
            print(f"Ready to show the author.\nInstagram: @{d['page'].lstrip('@')}, AI label {label}"
                  f"\nYouTube: {d['channel']}, titled \"{d['title']}\"")
        elif a.do == "approve":
            approve(a.folder, a.words, a.on)
            print(f"Recorded the yes for {' and '.join(a.on)}")
        else:
            print(f"Posted: {post(a.folder, a.platform, a.private)}")
    except Stop as e:
        print(e, file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as e:
        print(f"{e.cmd[0]} failed: {e.stderr}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
