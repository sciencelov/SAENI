"""Tools every agent can have: notes and the clock."""
from datetime import datetime

import memory
from registry import tool


@tool("Save a durable fact about the user to long-term memory. / Speichert eine dauerhafte Notiz.",
      {"fact": {"type": "string"}})
def remember(fact):
    """Store a fact in the agent's memory file (see memory.py)."""
    memory.add(fact)
    return "saved"


@tool("Current local date and time. / Aktuelles Datum und Uhrzeit.", {})
def now():
    """The model cannot know the time by itself, so it asks this tool."""
    return datetime.now().astimezone().isoformat(timespec="minutes")
