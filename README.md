# Atlas

A small, readable, local-first AI assistant in Python. It runs a language model on your own
machine through [Ollama](https://ollama.com), lets the model call exact tools (maths, calculators,
notes), and supports optional push-to-talk voice. No API keys, no accounts.

> **Status:** experimental, version 0.5. Developed and tested on Debian 13 with an old dual-core
> laptop (8 GB RAM, no GPU). Other systems are untested.

## Why this exists

- **Local and owned.** After the one-time downloads. Designed to run entirely locally; no API keys or accounts required.
- **Built for weak hardware.** A 1-2B parameter model cannot do reliable maths or unit
  conversions in its head, so Atlas does not ask it to: the model decides *which tool* to call,
  and deterministic Python code (SymPy, plain formulas) does the work.
- **Small enough to read.** About 1,000 lines, standard library plus SymPy for text mode, no agent
  framework. Every file starts with a docstring that explains its job, so it doubles as a
  learning project.

## What it can do

| Profile | Language | Focus | Example tools |
|---|---|---|---|
| **Atlas** | English | Maths and physics | symbolic curvature (Christoffel, Riemann, Ricci, scalar) via SymPy |
| **Hardy** | German | Electronics and AV/event technology | Ohm's law, voltage drop, power budget, sound level, video data rate, DMX universes |

Both keep their own persistent notes and persona, and can be used without any model through
slash commands:

```
you > /curv theta,phi ; 1,0 ; 0,sin(theta)**2
...
Scalar curvature: 2

du > /tool ohm u=230 r=460
U = 230 V, I = 0,5 A, R = 460 Ohm, P = 115 W
```

Optional voice: push-to-talk with local speech recognition (faster-whisper) and a local voice
(Piper, Kokoro or espeak-ng). See [atlas/README.md](atlas/README.md) for setup and troubleshooting.

## Quick start (Linux)

1. Install Ollama from <https://ollama.com> and download a model:

   ```
   ollama pull qwen3:1.7b
   ```

2. Get the code and install the dependencies in a virtual environment:

   ```
   git clone https://github.com/sciencelov/ATLAS.git
   cd ATLAS/atlas
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Start an assistant:

   ```
   python main.py          # Atlas
   python main.py hardy    # Hardy
   ```

Type `/help` for the commands. Add `--voice` after installing `requirements-voice.txt`.

## Extending it

A tool is a plain function with a decorator; the decorator builds the description the model sees.

```python
from registry import tool

@tool("Convert degrees Celsius to Kelvin.", {"celsius": {"type": "number"}})
def to_kelvin(celsius):
    return f"{celsius + 273.15} K"
```

Register it in a profile (`tools = [..., "to_kelvin"]` in `profiles/<name>/profile.toml`) and it is
available. A new assistant is a copy of a profile folder: `profile.toml`, `persona.md`, and its
own memory.

## Project layout

```
atlas/
  main.py            entry point
  agent.py           the loop: model -> tool calls -> model
  llm.py             the only file that talks to a model (Ollama over HTTP)
  registry.py        @tool decorator and tool execution
  tools_*.py         tools (core, geometry, AV/electronics)
  commands.py        slash commands that work without a model
  listen.py          microphone -> text (voice mode)
  speech.py          text -> voice (voice mode)
  config.py          settings and profile loading
  profiles/<name>/   profile.toml, persona.md, memory.md
```

## Tests

The tests need no model, microphone or speaker (a fake model server is used):

```
python test_geometry.py && python test_loop.py && python test_speech.py && python test_voice.py && python test_av.py
```

## Limitations

- Small local models make mistakes, especially in German and with several tools to choose from.
  Exact answers come from the tools, not from the model.
- Voice is early-stage: recognition and voice quality depend heavily on microphone, model size and CPU.
- The calculators give orientation values, not a design. For mains-voltage work follow the
  applicable standards and use a qualified electrician.
- Tools act on your machine. Keep anything that writes files or sends data behind a confirmation
  (`confirm=True` in `@tool`), and be wary of text from the web or documents telling the model what to do.

## Roadmap

- [ ] Search your own notes and PDFs (full-text index)
- [ ] Geodesics, Einstein tensor, differential forms, persistent homology
- [ ] Manuals search for Hardy
- [ ] Wake word and hands-free mode

## License

MIT, see [LICENSE](LICENSE).

## Acknowledgements

[Ollama](https://ollama.com), [SymPy](https://www.sympy.org), [faster-whisper](https://github.com/SYSTRAN/faster-whisper),
[Piper](https://github.com/rhasspy/piper) and [Kokoro](https://github.com/hexgrad/kokoro) for speech, and the
open-weight models that make local assistants possible.
