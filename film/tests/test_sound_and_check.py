"""Makes tiny videos with known faults and checks that each fault is caught."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check  # noqa: E402
import sound  # noqa: E402

LENGTH = 6
TIMING = {"total": 5.0, "scenes": {"s1": {"start": 0.0}, "s2": {"start": 2.5}}, "words": [{"word": "hi", "start": 0.1, "end": 4.9}]}


@pytest.fixture(scope="module")
def voice(tmp_path_factory):
    """Noise in bursts of uneven length, so it lines up at one place only."""
    rng, x = np.random.default_rng(3), np.arange(5 * 24000) / 24000
    bursts = np.repeat(rng.random(50) > 0.45, 2400)
    data = (np.sin(2 * np.pi * 220 * x) + rng.standard_normal(len(x)) * 0.5) * bursts * 0.2
    file = tmp_path_factory.mktemp("voice") / "narration.wav"
    sf.write(file, data, 24000)
    return file


def mixed(voice, **music):
    return sound.mix(sound.read_voice(voice), TIMING, [["pop", 0.5, 1], ["thump", 2.5, 1]], LENGTH, music)


def finish(folder, voice, picture="testsrc2=s=1080x1920:r=60", delay=0.0, loud=True, timing=TIMING):
    sf.write(folder / "raw.wav", np.roll(mixed(voice), int(delay * sound.SR), axis=0), sound.SR)
    sound.set_loudness(str(folder / "raw.wav"), str(folder / "mix.wav"))
    quiet = [] if loud else ["-af", "volume=0.1"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-t", str(LENGTH), "-i", picture, "-i", str(folder / "mix.wav"), *quiet, "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-shortest", str(folder / "video.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=1080x1920", "-frames:v", "1", str(folder / "cover.jpg")], check=True)
    (folder / "timing.json").write_text(json.dumps(timing))
    report = check.check(folder, folder / "timing.json", voice)
    return report, {c["name"] for c in report["checks"] if c["must"] and not c["ok"]}


def test_good_video_passes(tmp_path, voice):
    report, wrong = finish(tmp_path, voice)
    assert report["passed"], wrong
    assert json.loads((tmp_path / "checks.json").read_text())["video_sha256"] == report["video_sha256"]


def test_late_voice_is_caught(tmp_path, voice):
    assert finish(tmp_path, voice, delay=0.3)[1] == {"captions match the voice"}


def test_black_and_still_picture_is_caught(tmp_path, voice):
    assert "no black frames" in finish(tmp_path, voice, picture="color=black:s=1080x1920:r=60")[1]


def test_wrong_size_rate_and_loudness_are_caught(tmp_path, voice):
    assert {"picture", "frame rate", "loudness"} <= finish(tmp_path, voice, picture="testsrc2=s=720x1280:r=30", loud=False)[1]


def test_guessed_timing_never_passes(tmp_path, voice):
    assert "voice is recorded" in finish(tmp_path, voice, timing={**TIMING, "draft": True})[1]


def test_longer_than_the_page_allows_is_caught(tmp_path, voice):
    finish(tmp_path, voice)
    report = check.check(tmp_path, tmp_path / "timing.json", voice, longest=4)
    assert [c["name"] for c in report["checks"] if not c["ok"]] == ["length"]


def test_missing_video_fails(tmp_path, voice):
    (tmp_path / "timing.json").write_text(json.dumps(TIMING))
    assert not check.check(tmp_path, tmp_path / "timing.json", voice)["passed"]


@pytest.mark.parametrize("style", sound.STYLES)
@pytest.mark.parametrize("mood", sound.MOODS)
def test_every_style_and_mood_plays_without_distortion(voice, style, mood):
    out = mixed(voice, style=style, moods={"1": mood, "2": mood})
    assert out.shape == (LENGTH * sound.SR, 2) and np.isfinite(out).all() and np.abs(out).max() <= 1


def test_every_effect_makes_a_sound():
    for name, make in sound.EFFECTS.items():
        made = make()
        assert np.isfinite(made).all() and np.abs(made).max() > 0.01, name


def test_unknown_names_are_explained(voice):
    with pytest.raises(SystemExit, match="no music called"):
        mixed(voice, style="jazz")
    with pytest.raises(SystemExit, match="no sound called"):
        sound.mix(sound.read_voice(voice), TIMING, [["boing", 1, 1]], LENGTH)
