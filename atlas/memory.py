"""Long-term memory: a plain Markdown file per agent (profiles/<name>/memory.md).

Deliberately simple: one line per fact, easy to read and edit by hand. The file is put into
the system prompt at start-up, so the model "knows" it without any database.
"""
from datetime import date

import config


def load() -> str:
    """Return the saved notes (only the most recent MAX_MEMORY_CHARS, to keep the prompt small)."""
    if not config.MEMORY_FILE.exists():
        return "(nothing yet)"
    text = config.MEMORY_FILE.read_text(encoding="utf-8")
    return text[-config.MAX_MEMORY_CHARS:] or "(nothing yet)"


def add(fact: str) -> None:
    """Append one dated fact. Appending (never rewriting) means a crash cannot lose old notes."""
    with config.MEMORY_FILE.open("a", encoding="utf-8") as f:
        f.write(f"- [{date.today()}] {fact.strip()}\n")
