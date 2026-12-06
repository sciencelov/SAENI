# ATLAS

**A local-first, modular AI assistant built with Python and Ollama.**

## What is ATLAS?

ATLAS is an experimental personal AI assistant designed to run locally. It combines a language model with Python-based tools, persistent memory, and modular assistant profiles.

## What problem does it address?

ATLAS explores how to build a personal AI assistant that offers local execution, user control, extensibility, and reduced dependence on cloud-based services.

## Current features

- Local language model integration through Ollama.
- Interactive command-line interface.
- Tool execution through a modular registry.
- Persistent user notes and memory.
- Mathematical computation using SymPy.
- Multiple assistant profiles: ATLAS and Hardy.
- Early-stage voice interaction components.

## Installation and usage

**Requirements:** Python 3, Ollama, and a compatible local language model.

Clone the repository:

```bash
git clone https://github.com/sciencelov/ATLAS.git
cd ATLAS
```

Install the Python dependencies:

```bash
pip install -r atlas/requirements.txt
```

Download the model:

```bash
ollama pull qwen3:1.7b
```

Start ATLAS:

```bash
cd atlas
python3 main.py
```

## Project status

ATLAS is under active development. Its architecture and capabilities are evolving. Contributions, suggestions, and constructive feedback are welcome.

## Vision

To develop a reliable, modular, local-first personal assistant that can reason, compute, interact with its environment, and grow alongside its user.

## License

License information will be added.
