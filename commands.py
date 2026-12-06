"""Slash commands: deterministic, instant, and they work with no model at all."""
import ast
import re
import shlex

import config
import geometry
import memory
import registry
import tools  # noqa: F401  (registers the tools)

HELP = """commands (no model needed):
  /tools                                  list the tools this profile has
  /tool <name> key=value ...              run a tool, e.g. /tool ohm u=230 r=460
  /curv theta,phi ; 1,0 ; 0,sin(theta)**2 curvature of a metric (coords ; row ; row ...)
  /remember <fact>   /memory              save / show notes (also: "remember that ...")
  /voice on|off                           talk (Enter = start/stop recording)
  /help, /exit
anything else goes to the local model."""


def handle(line):
    """Return None if `line` is not a command, 'quit' to exit, True if handled."""
    if not line.startswith("/"):
        return None
    cmd, _, arg = line[1:].partition(" ")
    arg = arg.strip()
    try:
        if cmd in ("exit", "quit"):
            return "quit"
        if cmd == "help":
            print(HELP)
        elif cmd == "tools":
            for name in registry.enabled():
                d = registry.REGISTRY[name]["schema"]["function"]["description"]
                print(f"  {name}: {d}")
        elif cmd == "tool":
            # "ohm u=230 r=460" -> name "ohm", kwargs {"u": 230, "r": 460}
            name, *items = shlex.split(arg)
            kwargs = {}
            for item in items:
                k, _, v = item.partition("=")
                try:
                    kwargs[k] = ast.literal_eval(v)      # numbers and lists like [90,90]
                except (ValueError, SyntaxError):
                    kwargs[k] = v                        # anything else stays a string
            print(registry.run(name, kwargs))
        elif cmd == "now":
            print(registry.run("now", {}))
        elif cmd == "memory":
            print(memory.load())
        elif cmd == "remember":
            memory.add(arg); print(config.ACK)
        elif cmd == "curv":
            head, *rows = [p.strip() for p in arg.split(";")]
            coords = [c.strip() for c in head.split(",")]
            metric = [[e.strip() for e in r.split(",")] for r in rows]
            print(geometry.report(coords, metric))
        else:
            print(f"unknown command /{cmd}  (try /help)")
    except Exception as e:
        print(f"error: {e}")
    return True


# Matches "remember that ...", "please remember: ...", "merk dir, dass ...", "bitte merke dir ..."
_REMEMBER = re.compile(
    r"^(?:please\s+|bitte\s+)?(?:remember|merk(?:e)?\s+dir)[:,]?(?:\s+(?:that|dass))?[:,]?\s+(.+)$", re.I)


def natural(line):
    """'remember that ...' / 'merk dir, dass ...' is saved directly, no model needed."""
    m = _REMEMBER.match(line)
    if not m:
        return False
    memory.add(m.group(1))
    print(config.ACK)
    return True
