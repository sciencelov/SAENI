"""Text -> speech.

Pipeline: model text -> clean() (make it speakable) -> SentenceBuffer (cut into sentences)
-> Speaker (queue + background thread) -> a voice engine ("backend").

Engines, best first; the first one that works is used and the next is the fallback:
    Kokoro   natural voice, English only, needs extra files (see README)
    Piper    good neural voice, many languages, light on the CPU
    espeak-ng robotic but always works (this is the voice you get if nothing else is set up)
"""
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import wave

import config

# A sentence ends at . ! ? followed by whitespace, or at a line break.
_SENT_END = re.compile(r"(?<=[.!?])\s+|\n+")
# Greek letters are not pronounced by most voices; say their names instead.
GREEK = {"θ": "theta", "φ": "phi", "ϕ": "phi", "π": "pi", "λ": "lambda", "μ": "mu",
         "ν": "nu", "σ": "sigma", "ρ": "rho", "α": "alpha", "β": "beta", "γ": "gamma",
         "Γ": "Gamma", "δ": "delta", "ε": "epsilon", "ω": "omega", "τ": "tau", "ψ": "psi",
         "κ": "kappa", "Ω": "Omega", "Δ": "Delta"}


def _say_units(text):
    """Speak symbols that follow a number as words, using the profile's [say] table.

    "230 V" -> "230 Volt". Only after a digit, and only if no letter follows, so words such
    as "VDE" or "Watt" are never touched. Longest symbols first so "kHz" wins over "Hz".
    """
    for symbol, word in sorted(config.SAY.items(), key=lambda kv: -len(kv[0])):
        text = re.sub(rf"(?<=\d)\s*{re.escape(symbol)}(?![A-Za-zÄÖÜäöüß])", f" {word}", text)
    return text


def clean(text):
    """Make model output speakable: units to words, no markdown, LaTeX dollars, emoji or odd symbols."""
    text = re.sub(r"```.*?```", " (code omitted) ", text, flags=re.S)   # never read code blocks aloud
    text = _say_units(text)                                             # before symbols are stripped
    text = re.sub(r"\$+([^$]*)\$+", r"\1", text)                        # $\theta$ -> \theta
    for g, name in GREEK.items():
        text = text.replace(g, f" {name} ")
    text = re.sub(r"[*_`#>~|]+", "", text)                              # markdown characters
    text = re.sub(r"[^\x00-\x7F\u00C0-\u024F\u2018-\u201D]", "", text) # drops emoji, keeps umlauts
    return re.sub(r"\s+", " ", text).strip()


class SentenceBuffer:
    """Collects streamed text and releases it sentence by sentence.

    Speaking whole sentences as soon as they are complete (instead of waiting for the full
    answer) is the main trick that makes the voice feel fluid.
    """

    def __init__(self):
        self.buf = ""

    def feed(self, token):
        """Add a piece of text; return the list of sentences that are now complete."""
        self.buf += token
        parts = _SENT_END.split(self.buf)
        self.buf = parts.pop()                 # the last piece may still be unfinished: keep it
        return [p for p in parts if p.strip()]

    def flush(self):
        """End of the answer: release whatever is left."""
        rest, self.buf = self.buf, ""
        return [rest] if rest.strip() else []


# ---- engines: each is a function text -> None that blocks until the text has been spoken ----

def _play(samples, rate):
    """Play audio through the speakers and wait until it is finished."""
    import sounddevice as sd
    sd.play(samples, rate)
    sd.wait()


def _play_wav(path):
    """Play a 16-bit WAV file."""
    import numpy as np
    with wave.open(path) as w:
        rate, ch = w.getframerate(), w.getnchannels()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    if ch > 1:
        data = data.reshape(-1, ch)
    _play(data, rate)


def _find_piper_voice():
    """The configured Piper voice, else any voice file of the profile's language in data/voices/.

    So dropping e.g. de_DE-thorsten-high.onnx into that folder is enough to upgrade the voice.
    """
    if config.PIPER_VOICE.exists():
        return config.PIPER_VOICE
    found = sorted(config.VOICES.glob(f"{config.LANGUAGE}_*.onnx"))
    return found[-1] if found else None


def _piper(voice):
    """Piper: synthesise to a temporary WAV file with the piper command, then play it."""
    def speak(text):
        with tempfile.NamedTemporaryFile(suffix=".wav") as f:
            r = subprocess.run([sys.executable, "-m", "piper", "-m", str(voice), "-f", f.name],
                               input=text.encode(), capture_output=True)
            if r.returncode != 0:
                raise RuntimeError("piper failed: " + r.stderr.decode()[-300:])
            _play_wav(f.name)
    return speak


def _kokoro():
    """Kokoro (82M parameters, Apache 2.0): the most natural voice here, but heavier on the CPU."""
    engine = None                          # created on first use; loading takes a few seconds

    def speak(text):
        nonlocal engine
        if engine is None:
            from kokoro_onnx import Kokoro
            engine = Kokoro(str(config.KOKORO_MODEL), str(config.KOKORO_VOICES))
        samples, rate = engine.create(text, voice=config.KOKORO_VOICE, speed=1.0, lang=config.KOKORO_LANG)
        _play(samples, rate)
    return speak


def _espeak():
    """espeak-ng: formant synthesis. Small and reliable, but it will always sound like a robot."""
    def speak(text):
        subprocess.run(["espeak-ng", "-v", config.ESPEAK_VOICE, "-s", "165", text], check=True)
    return speak


def default_backend():
    """Build the list of available engines and return one speak() that falls back automatically.

    If an engine fails while speaking (e.g. a broken voice file), it is dropped for the rest
    of the session and the next one takes over, so the agent never goes silent unexpectedly.
    """
    chain = []
    if config.KOKORO_VOICE and config.KOKORO_MODEL.exists() and config.KOKORO_VOICES.exists():
        chain.append(("kokoro", _kokoro()))
    piper_voice = _find_piper_voice()
    if piper_voice:
        chain.append((f"piper ({piper_voice.stem})", _piper(piper_voice)))
    if shutil.which("espeak-ng"):
        chain.append(("espeak-ng", _espeak()))
    if not chain:
        raise RuntimeError("no voice available: run 'sudo apt install espeak-ng' "
                           "or put a Piper voice in data/voices/")
    print("[voice] engines in order: " + ", ".join(name for name, _ in chain))

    def speak(text):
        while chain:
            name, fn = chain[0]
            try:
                return fn(text)
            except Exception as e:
                print(f"\n[voice] {name} failed ({e}); trying next")
                chain.pop(0)
        raise RuntimeError("all voice backends failed")
    return speak


class Speaker:
    """Speaks queued sentences, in order, on a background thread.

    The thread lets the model keep generating the next sentence while the previous one is
    being spoken. `say()` returns immediately; `wait()` blocks until the queue is empty.
    """

    def __init__(self, backend=None):
        self.backend = backend or default_backend()
        self.q = queue.Queue()
        threading.Thread(target=self._run, daemon=True).start()   # daemon: dies with the program

    def say(self, sentence):
        """Queue a sentence (cleaned and length-capped) for speaking."""
        s = clean(sentence)[:config.MAX_SPOKEN_CHARS]
        if s:
            self.q.put(s)

    def wait(self):
        """Block until everything queued so far has been spoken."""
        self.q.join()

    def _run(self):
        """Worker loop: take a sentence, speak it, repeat. Errors are printed, never fatal."""
        while True:
            s = self.q.get()
            try:
                self.backend(s)
            except Exception as e:
                print(f"\n[voice error] {e}")
            finally:
                self.q.task_done()
