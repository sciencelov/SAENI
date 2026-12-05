"""Entry point:  python main.py [profile] [--voice]   e.g.  python main.py hardy --voice"""
import sys

import config

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    config.load(args[0] if args else "atlas")   # must happen before agent is imported
    from agent import chat
    chat(voice="--voice" in sys.argv)
