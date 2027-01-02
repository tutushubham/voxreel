"""No test here talks to Instagram, YouTube or GitHub."""
import hashlib
import json
import subprocess

import pytest

import post as p


@pytest.fixture(scope="session")
def clip(tmp_path_factory):
    f = tmp_path_factory.mktemp("clip") / "v.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=blue:s=90x160:r=30:d=4", "-f", "lavfi", "-i",
                    "sine=d=4:r=48000", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-c:a", "aac", "-b:a", "192k", str(f)], check=True)
    return f.read_bytes()


@pytest.fixture
def reel(tmp_path, clip):
    d = tmp_path / "my-reel" / "final"
    d.mkdir(parents=True)
    (d / "video.mp4").write_bytes(clip)
    (d / "cover.jpg").write_bytes(b"jpeg")
    (d / "caption.txt").write_text("Hello #one")
    (d / "checks.json").write_text(json.dumps({"passed": True, "video_sha256": hashlib.sha256(clip).hexdigest()}))
    (d / "post.json").write_text(json.dumps({"page": "@tech", "channel": "@techtube", "title": "T", "voice_is_a_copy": True}))
    return d


@pytest.fixture
def web(monkeypatch):
    """Pretend servers. Records every request."""
    seen = []
    state = {"username": "tech", "handle": "@techtube", "publish_fails": False, "status": ["IN_PROGRESS", "FINISHED"]}

    def call(method, url, *, token="", form=None, data=None, headers=None):
        seen.append((method, url, form, data if isinstance(data, bytes) else None))
        if "/me?" in url:
            return 200, {}, {"user_id": "7", "username": state["username"]}
        if url.endswith("/media_publish"):
            if state["publish_fails"]:
                raise p.Stop("lost connection")
            return 200, {}, {"id": "M"}
        if url.endswith("/media"):
            return 200, {}, {"id": "C"}
        if "status_code" in url:
            return 200, {}, {"status_code": state["status"].pop(0)}
        if "permalink" in url:
            return 200, {}, {"permalink": "https://ig/reel"}
        if "oauth2" in url:
            return 200, {}, {"access_token": "t"}
        if "/channels" in url:
            return 200, {}, {"items": [{"id": "UC1", "snippet": {"title": "Tech", "customUrl": state["handle"]}}]}
        if "uploadType" in url:
            return 200, {"Location": "https://session"}, {}
        if url == "https://session":
            return 201, {}, {"id": "V", "status": {"privacyStatus": "public"}}
        if "processingDetails" in url:
            return 200, {}, {"items": [{"processingDetails": {"processingStatus": "succeeded"}}]}
        if "thumbnails" in url:
            return 200, {}, {}
        raise AssertionError(url)
    monkeypatch.setattr(p, "call", call)
    monkeypatch.setattr(p.time, "sleep", lambda s: None)
    monkeypatch.setattr(p, "host", lambda files: (["https://v", "https://c"], lambda: seen.append("removed")))
    for name in ("INSTAGRAM_TOKEN", "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"):
        monkeypatch.setenv(name, "x")
    return seen, state


def test_nothing_is_sent_without_a_yes(reel, web):
    for place in p.PLATFORMS:
        with pytest.raises(p.Stop, match="hasn't approved"):
            p.post(reel, place)
    assert web[0] == []


def test_a_yes_for_one_place_doesnt_cover_the_other(reel, web):
    p.approve(reel, "yes", ["youtube"])
    with pytest.raises(p.Stop, match="doesn't cover instagram"):
        p.post(reel, "instagram")
    assert web[0] == []


@pytest.mark.parametrize("name,text", [("caption.txt", "Changed"), ("cover.jpg", "other"), ("post.json", None)])
def test_any_change_cancels_the_yes(reel, web, name, text):
    p.approve(reel, "yes", ["youtube"])
    f = reel / name
    f.write_text(text or f.read_text().replace('"T"', '"New"'))
    with pytest.raises(p.Stop, match="changed after"):
        p.post(reel, "youtube")
    assert web[0] == []


def test_failed_checks_stop_it(reel):
    (reel / "checks.json").write_text('{"passed": "true"}')
    with pytest.raises(p.Stop, match="passed its checks"):
        p.approve(reel, "yes", ["youtube"])


def test_checks_must_be_about_this_video(reel, web):
    p.approve(reel, "yes", ["youtube"])
    with (reel / "video.mp4").open("ab") as f:
        f.write(b"changed")
    with pytest.raises(p.Stop, match="different video"):
        p.post(reel, "youtube")
    assert web[0] == []


def test_instagram_post_carries_the_label_and_cleans_up(reel, web):
    p.approve(reel, "yes", ["instagram"])
    assert p.post(reel, "instagram") == "https://ig/reel"
    form = next(s[2] for s in web[0] if s[1].endswith("/media"))
    assert form["is_ai_generated"] == "true" and form["caption"] == "Hello #one"
    assert web[0].count("removed") == 1
    done = p.history(reel)["instagram"]
    assert (done["id"], done["link"]) == ("M", "https://ig/reel") and done["at"]
    with pytest.raises(p.Stop, match="Already posted"):
        p.post(reel, "instagram")


@pytest.mark.parametrize("place,key,value", [("instagram", "username", "tutushubham"), ("youtube", "handle", "@other")])
def test_wrong_account_is_refused(reel, web, place, key, value):
    web[1][key] = value
    p.approve(reel, "yes", [place])
    with pytest.raises(p.Stop, match="the key belongs to"):
        p.post(reel, place)
    assert not any(s[0] in ("POST", "PUT") and "oauth2" not in s[1] for s in web[0])


def test_a_half_finished_post_is_never_repeated(reel, web):
    web[1]["publish_fails"] = True
    p.approve(reel, "yes", ["instagram"])
    with pytest.raises(p.Stop, match="lost connection"):
        p.post(reel, "instagram")
    sent = len(web[0])
    with pytest.raises(p.Stop, match="stopped halfway"):
        p.post(reel, "instagram")
    assert len(web[0]) == sent and "removed" in web[0]


def test_youtube_private_test(reel, web):
    p.approve(reel, "yes", ["youtube"])
    p.post(reel, "youtube", private=True)
    body = json.loads(next(s[3] for s in web[0] if "uploadType" in s[1]))
    assert body["status"]["privacyStatus"] == "private"
    p.post(reel, "youtube")  # a test doesn't count as the real post
    assert set(p.history(reel)) == {"youtube-test", "youtube"}


def test_the_posting_copy_meets_instagrams_limits(reel):
    ready = p.prepare(reel)
    data = ready.read_bytes()
    assert data.find(b"moov") < data.find(b"mdat") and b"elst" not in data
    assert int(p.probe(ready)["audio"]["bit_rate"]) < 140_000


def test_all_problems_are_listed_together(reel):
    (reel / "caption.txt").write_text("a < b " + " ".join(f"#t{i}" for i in range(6)))
    found = " ".join(p.problems(reel))
    assert "6 hashtags" in found and "< or >" in found


def test_errors_dont_show_the_key(monkeypatch):
    def refuse(*a, **k):
        raise OSError("refused")
    monkeypatch.setattr(p.urllib.request, "urlopen", refuse)
    with pytest.raises(p.Stop) as e:
        p.call("GET", "https://x/y?access=SECRET1", token="SECRET2")
    assert "SECRET" not in str(e.value)
