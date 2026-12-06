"""Settings for the whole program.

Two layers:
  1. Global defaults in this file (model server address, context size, ...).
  2. Per-agent settings in profiles/<name>/profile.toml, loaded by `load()`.
     A profile overrides the defaults below, so SAENI and Hardy share one code base.

Other modules read values as `config.NAME`, `config.MODEL`, ... Because `load()` rewrites
these module-level variables, call it BEFORE importing modules that read them at import time
(main.py does this).
"""
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent
PROFILES = ROOT / "profiles"
VOICES = ROOT / "data" / "voices"      # downloaded voice files live here
VOICES.mkdir(parents=True, exist_ok=True)

# ---------- global settings (same for every profile) ----------
OLLAMA_URL = "http://localhost:11434"
NUM_CTX = 4096            # context window in tokens; bigger = more RAM
THINK = False             # False = no hidden "thinking" pass (far faster on a CPU)
TIMEOUT = 300             # seconds; the first model load from a slow disk can take a while
MAX_STEPS = 6             # max rounds of "model asks for a tool -> we run it" per question
MAX_HISTORY = 16          # chat messages kept (besides the system prompt)
MAX_MEMORY_CHARS = 2000   # small models: keep the saved-notes part of the prompt short
MAX_SPOKEN_CHARS = 600    # cap per spoken sentence

WHISPER_THREADS = 4       # CPU threads for speech recognition
WHISPER_BEAM = 5          # beam search width: higher = more accurate but slower (1 = greedy)
SAMPLE_RATE = 16000       # Whisper expects 16 kHz mono audio
MIC_DEVICE = None         # None = system default; run `python listen.py` to list devices

KOKORO_MODEL = VOICES / "kokoro-v1.0.onnx"      # optional high-quality English voice
KOKORO_VOICES = VOICES / "voices-v1.0.bin"

# ---------- per-profile defaults (profile.toml overrides these) ----------
_DEFAULTS = dict(
    NAME="Saeni", LANGUAGE="en", USER_LABEL="you", MODEL="qwen3:1.7b",
    WHISPER_MODEL="small.en", VOCAB="",
    PIPER_VOICE=VOICES / "en_GB-alan-medium.onnx", ESPEAK_VOICE="en-gb",
    KOKORO_VOICE=None, KOKORO_LANG="en-gb",
    ACK="Noted.", NOTES_LABEL="Known about the user:",
    VOICE_RULE="Your reply will be spoken aloud: plain sentences only, no markdown, no lists.",
    TOOLS=["remember", "now"], SAY={},
)


def available():
    """Names of all profiles (folders in profiles/ that contain a profile.toml)."""
    return sorted(p.name for p in PROFILES.iterdir() if (p / "profile.toml").exists())


def load(profile="saeni"):
    """Activate a profile: reset to defaults, then apply profiles/<profile>/profile.toml.

    Also sets PERSONA_FILE / MEMORY_FILE (so every agent keeps its own memory) and
    VOCAB_TERMS (the single words of VOCAB, used to auto-correct misheard words).
    """
    folder = PROFILES / profile
    if not (folder / "profile.toml").exists():
        raise SystemExit(f"unknown profile '{profile}'. available: {', '.join(available())}")
    globals().update(_DEFAULTS)                       # forget the previously loaded profile
    cfg = tomllib.loads((folder / "profile.toml").read_text(encoding="utf-8"))
    for key, value in cfg.items():
        key = key.upper()                             # profile key "model" -> config.MODEL
        globals()[key] = VOICES / value if key == "PIPER_VOICE" else value
    globals().update(
        PROFILE=profile,
        PERSONA_FILE=folder / "persona.md",
        MEMORY_FILE=folder / "memory.md",
        VOCAB_TERMS=re.findall(r"[A-Za-zÄÖÜäöüß\-]{5,}", globals()["VOCAB"]),   # single words, 5+ letters
    )


load("saeni")
