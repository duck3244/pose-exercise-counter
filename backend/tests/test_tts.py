import time

from backend.core.feedback.tts import AsyncTTS


def test_cooldown_dedupe_without_engine():
    tts = AsyncTTS(cooldown_s=0.5)
    if tts.available:
        tts.start()
    ok1 = tts.say("hello", key="h")
    ok2 = tts.say("hello", key="h")
    if tts.available:
        assert ok1 is True
        assert ok2 is False
    else:
        assert ok1 is False
        assert ok2 is False
    tts.stop()


def test_different_keys_independent():
    tts = AsyncTTS(cooldown_s=10.0)
    if not tts.available:
        return
    tts.start()
    assert tts.say("msg a", key="a") is True
    assert tts.say("msg b", key="b") is True
    assert tts.say("msg a", key="a") is False
    tts.stop()


def test_cooldown_expires():
    tts = AsyncTTS(cooldown_s=0.2)
    if not tts.available:
        return
    tts.start()
    assert tts.say("x", key="k") is True
    assert tts.say("x", key="k") is False
    time.sleep(0.25)
    assert tts.say("x", key="k") is True
    tts.stop()
