"""The persona is a text file you own (profiles/<name>/persona.md): who the agent is and how it talks."""
import config

# Only used if a profile has no persona.md yet; the shipped profiles all have one.
DEFAULT = """You are a personal assistant: calm, precise, never gushing.
Keep answers short: one to three sentences unless asked for more.
If you do not know something, say so. Never invent results."""


def load():
    """Read the persona (creating a generic one on first use). Capped so it cannot swamp a small model."""
    if not config.PERSONA_FILE.exists():
        config.PERSONA_FILE.write_text(DEFAULT, encoding="utf-8")
    return config.PERSONA_FILE.read_text(encoding="utf-8")[:1500]
