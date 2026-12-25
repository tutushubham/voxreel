from caption_words import fill_gaps, use_script_words


def w(word, start, end):
    return {"word": word, "start": start, "end": end}


def test_misheard_words_are_replaced_and_share_the_time():
    heard = [w("goal", 0, 1), w("extrude", 1, 2), w("for.", 2, 3)]
    assert use_script_words("goal it stood for.", heard) == [
        w("goal", 0, 1), w("it", 1, 1.5), w("stood", 1.5, 2), w("for.", 2, 3)]


def test_extra_heard_words_are_dropped():
    assert use_script_words("a b", [w("a", 0, 1), w("um", 1, 2), w("b", 2, 3)]) == [
        w("a", 0, 1), w("b", 2, 3)]


def test_missed_words_have_no_time_yet():
    assert use_script_words("a b", [w("a", 0, 1)])[1] == w("b", None, None)


def test_nothing_heard():
    assert use_script_words("a b", []) == []


def test_untimed_words_share_the_gap():
    words = [w("Step", 0, 1), w("one,", None, None), w("a", None, None), w("gate", 3, 4)]
    assert fill_gaps(words) == [w("Step", 0, 1), w("one,", 1, 2), w("a", 2, 3), w("gate", 3, 4)]
