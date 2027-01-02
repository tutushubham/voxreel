import numpy as np

from natural_pauses import breathe

R = 24000


def speech(*pauses):
    """Half-second tones with the given pauses, in seconds, after each one."""
    tone = np.sin(np.arange(R // 2) * 0.05).astype("float32") * 0.3
    return np.concatenate([part for p in pauses for part in (tone, np.zeros(int(p * R), "float32"))])


def test_short_pauses_are_untouched():
    x = np.concatenate([speech(0.2, 0.3), speech(0)])
    assert abs(len(breathe(x, R, end=0)) - len(x)) < 0.03 * R


def test_long_pauses_shrink_but_stay_longer_than_short_ones():
    def pause(p):
        return len(breathe(np.concatenate([speech(p), speech(0)]), R, end=0)) / R - 1
    assert pause(0.3) < pause(0.8) < pause(1.4) < 1.0
