import config
import listen
import speech


def test_sentence_buffer():
    b = speech.SentenceBuffer()
    out = []
    for tok in ["Hello", " there.", " How", " are you?", " Fine", "."]:
        out += b.feed(tok)
    assert out == ["Hello there.", "How are you?"]
    assert b.flush() == ["Fine."]


def test_clean():
    assert speech.clean("**Bold** $\\theta$ and θ 🌟 `x`") == "Bold \\theta and theta x"
    assert "code omitted" in speech.clean("a ```print(1)``` b")


def test_speaker_order():
    got = []
    s = speech.Speaker(backend=got.append)
    for t in ["One.", "Two.", "Three."]:
        s.say(t)
    s.wait()
    assert got == ["One.", "Two.", "Three."]


def test_units_spoken_as_words_german():
    """Hardy: '230 V', '16 A' and '14,26 Gbit/s' must be read as words, but 'VDE' and 'Watt' stay."""
    config.load("hardy")
    out = speech.clean("230 V, 16 A, 11,43 %, 14,26 Gbit/s, 20 °C, 50 m, VDE und 5 Watt")
    for expected in ["230 Volt", "16 Ampere", "11,43 Prozent", "Gigabit pro Sekunde",
                     "20 Grad Celsius", "50 Meter", "VDE", "5 Watt"]:
        assert expected in out, (expected, out)
    config.load("atlas")


def test_vocab_correction():
    """Near-misses of profile vocabulary are fixed; ordinary words are not touched."""
    config.load("atlas")
    assert listen.correct("the Christophel symbols of the Rieman tensor") == \
        "the Christoffel symbols of the Riemann tensor"
    assert listen.correct("hello there my friend") == "hello there my friend"
    assert listen.correct("a sensor reading") == "a sensor reading"                 # not a mishearing
    assert listen.correct("two tensors and metrics") == "two tensors and metrics"   # endings stay


def test_piper_voice_discovery(tmp_path):
    """Any voice file of the profile's language in data/voices is found, even if not named in profile.toml."""
    config.load("hardy")
    config.VOICES, old = tmp_path, config.VOICES
    config.PIPER_VOICE = tmp_path / "missing.onnx"
    (tmp_path / "de_DE-thorsten-high.onnx").write_text("x")
    assert speech._find_piper_voice().name == "de_DE-thorsten-high.onnx"
    config.VOICES = old
    config.load("atlas")


if __name__ == "__main__":
    import pathlib, tempfile
    test_sentence_buffer(); test_clean(); test_speaker_order()
    test_units_spoken_as_words_german(); test_vocab_correction()
    test_piper_voice_discovery(pathlib.Path(tempfile.mkdtemp()))
    print("speech ok")
