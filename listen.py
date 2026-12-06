"""Speech -> text: push-to-talk recording and local Whisper (faster-whisper) transcription.

Run `python listen.py` for a microphone test: it lists audio devices, records 4 seconds,
reports the volume and shows what Whisper understood. Use it when recognition is bad.
"""
import difflib
import re

import config

_model = None   # the Whisper model is loaded once, on first use (loading takes seconds)


def _whisper():
    """Load (once) and return the Whisper model. The first call downloads the weights."""
    global _model
    if _model is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise RuntimeError("missing package: pip install faster-whisper")
        print(f"(loading speech model '{config.WHISPER_MODEL}'; the first run downloads it)")
        # int8 = compressed weights: about half the RAM and faster on a CPU, almost no accuracy loss
        _model = WhisperModel(config.WHISPER_MODEL, device="cpu", compute_type="int8",
                              cpu_threads=config.WHISPER_THREADS)
    return _model


def record():
    """Record from the microphone until the user presses Enter; return mono float32 audio at 16 kHz.

    Tip: wait a moment after the prompt before speaking, and keep the mic close; the first
    syllable is the one most often lost.
    """
    try:
        import numpy as np
        import sounddevice as sd
    except ImportError:
        raise RuntimeError("missing: pip install sounddevice  and  sudo apt install libportaudio2")
    chunks = []

    def callback(indata, frames, time, status):
        chunks.append(indata.copy())     # called by the audio system many times per second

    with sd.InputStream(samplerate=config.SAMPLE_RATE, channels=1, dtype="float32",
                        device=config.MIC_DEVICE, callback=callback):
        input("  [recording] press Enter to stop ")
    return np.concatenate(chunks)[:, 0] if chunks else np.zeros(0, dtype="float32")


def normalize(audio):
    """Remove DC offset and scale the loudest sample to 0.9.

    Quiet microphones are a very common cause of bad recognition; this evens out the volume.
    Near-silence (peak < 0.005) is left alone so that background hiss is not amplified.
    """
    import numpy as np
    if len(audio) == 0:
        return audio
    audio = audio - audio.mean()
    peak = float(np.abs(audio).max())
    if peak < 0.005:
        return audio
    return (audio * (0.9 / peak)).astype("float32")


def correct(text):
    """Fix near-misses of vocabulary terms: "Christophel" -> "Christoffel".

    Each word is compared with the single-word terms from the profile's `vocab`. A word is only
    replaced if it is very similar (>= 0.8), starts with the same letter and has nearly the same
    length, so ordinary words ("sensor" vs "tensor") are left alone.
    """
    terms = {t.lower(): t for t in config.VOCAB_TERMS}
    if not terms:
        return text

    def fix(match):
        word = match.group(0)
        if len(word) < 5:
            return word
        if word.lower() in terms:
            return terms[word.lower()]
        hit = difflib.get_close_matches(word.lower(), terms, n=1, cutoff=0.8)
        if not hit:
            return word
        # "tensors" vs "tensor": a mere ending is not a mishearing, keep the word as spoken
        if word.lower().startswith(hit[0]):      # extra ending (plural, -s, -ed), not a mishearing
            return word
        if hit[0][0] != word[0].lower() or abs(len(hit[0]) - len(word)) > 2:
            return word
        return terms[hit[0]]

    return re.sub(r"[A-Za-zÄÖÜäöüß\-]+", fix, text)


def transcribe(audio):
    """Turn audio into text. Returns "" if nothing was said.

    What helps accuracy here: the fixed language (no guessing), a beam search, the voice-activity
    filter (cuts silence/noise, which otherwise makes Whisper hallucinate), and `initial_prompt`
    (the profile's vocab: tells the model which words to expect).
    """
    if len(audio) < config.SAMPLE_RATE * 0.3:       # shorter than 0.3 s: accidental key press
        return ""
    segments, _ = _whisper().transcribe(
        normalize(audio), language=config.LANGUAGE, beam_size=config.WHISPER_BEAM,
        vad_filter=True, initial_prompt=config.VOCAB or None)
    return correct(" ".join(s.text.strip() for s in segments).strip())


if __name__ == "__main__":
    # Microphone test: devices, volume, and what Whisper hears.
    import numpy as np
    import sounddevice as sd
    print(sd.query_devices())
    print(f"\nDefault input: {sd.default.device[0]}  (set MIC_DEVICE in config.py to change)")
    input("Press Enter, then speak a sentence for 4 seconds... ")
    rec = sd.rec(int(4 * config.SAMPLE_RATE), samplerate=config.SAMPLE_RATE, channels=1,
                 dtype="float32", device=config.MIC_DEVICE)
    sd.wait()
    audio = rec[:, 0]
    peak = float(np.abs(audio).max())
    print(f"\npeak volume: {peak:.3f}  ({'too quiet - raise the input gain' if peak < 0.05 else 'ok'})")
    print("heard:", transcribe(audio) or "(nothing)")
