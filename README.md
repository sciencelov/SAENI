# SAENI v0.5 - local agents with a voice (profiles: SAENI, Hardy)

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    pip install -r requirements-voice.txt     # only if you want voice
    python main.py                 # SAENI (English, maths/physics)
    python main.py hardy --voice   # Hardy (Deutsch, Elektronik/AV), with voice

Needs Ollama with the model named in profile.toml (ollama pull qwen3:1.7b).
Tests (no model, mic or speaker needed): python test_geometry.py; test_loop.py; test_speech.py; test_voice.py; test_av.py

## Profiles = the personality of an agent
profiles/<name>/profile.toml   language, model, hearing, voice, tools, vocabulary, unit words ([say])
profiles/<name>/persona.md     who it is and how it talks
profiles/<name>/memory.md      what it remembers
New agent = copy a profile folder, edit those files.

## If it MISHEARS you (speech recognition)
1. Test your microphone:  python listen.py   (shows devices, volume, and what Whisper heard)
   - "too quiet": raise input gain in the system sound settings, speak closer (a headset beats a laptop mic)
2. Bigger model: whisper_model in profile.toml. base < small < medium. "small" is the sweet spot here;
   use "base"/"base.en" only if it is too slow. German needs the multilingual names (no ".en").
3. vocab in profile.toml: the words you use often. They are given to Whisper as a hint and also
   used to auto-correct near-misses. Add your own terms.
4. WHISPER_BEAM in config.py: 5 is accurate, 1 is fastest.
5. Quiet room, one speaker, wait a beat after the prompt before talking. The terminal shows
   "you said > ..." so you can see exactly what was understood.

## If the VOICE sounds like a robot
The robot is espeak-ng, the always-works fallback. At start-up SAENI prints "[voice] engines in
order: ..." - if the list starts with espeak-ng, no better voice is installed yet.
- Piper (neural, light, many languages), in the venv:
      pip install piper-tts
      cd data/voices
      # English British male:
      curl -LO https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium/en_GB-alan-medium.onnx
      curl -LO https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium/en_GB-alan-medium.onnx.json
      # German (medium; or "high" = larger model, same URL pattern with .../thorsten/high/de_DE-thorsten-high.*):
      curl -LO https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten/medium/de_DE-thorsten-medium.onnx
      curl -LO https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten/medium/de_DE-thorsten-medium.onnx.json
  A voice file of the right language in data/voices is picked up automatically.
- Kokoro (most natural, English; heavier): pip install kokoro-onnx, then download kokoro-v1.0.onnx and
  voices-v1.0.bin into data/voices (links in the kokoro-onnx project README). May be too slow on an old CPU;
  if so SAENI falls back to Piper by itself.
- Units are spoken as words ("230 V" -> "230 Volt") via [say] in profile.toml.

## Voice and mic setup (one time, as root)
    apt install libportaudio2 espeak-ng

## Without a model (always works)
    /tools     /tool ohm u=230 r=460     /tool spannungsfall laenge_m=50 strom_a=16 querschnitt_mm2=2.5
    /curv theta,phi ; 1,0 ; 0,sin(theta)**2     (use a dot as decimal separator)

## Code map (every file starts with a docstring explaining its job)
main.py -> agent.py (loop) -> llm.py (Ollama) | registry.py + tools_*.py (tools) | commands.py
listen.py (mic -> text) | speech.py (text -> voice) | config.py (profiles) | geometry.py | memory.py | persona.py
