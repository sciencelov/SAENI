"""Tool registry: how a plain Python function becomes something the model can call.

A "tool" is a function plus a JSON description (name, what it does, parameters). The model
never runs code itself: it only answers "please call tool X with these arguments", and
`run()` below executes it and hands the result back. That keeps all real computation in
code you can read and test.
"""
import json

import config

REGISTRY = {}   # tool name -> {"fn": function, "confirm": bool, "schema": JSON description}


def tool(description, params, required=None, confirm=False):
    """Decorator: register a function as a tool.

    description: one or two sentences for the model; this decides when it picks the tool.
    params:      {"arg": {"type": "number"}, ...}  (JSON-schema types)
    required:    argument names that must be given (default: all of them)
    confirm:     if True, ask the human "[y/N]" before every run (for risky tools)
    """
    def deco(fn):
        REGISTRY[fn.__name__] = {
            "fn": fn, "confirm": confirm,
            "schema": {"type": "function", "function": {
                "name": fn.__name__, "description": description,
                "parameters": {"type": "object", "properties": params,
                               "required": list(params) if required is None else required}}},
        }
        return fn
    return deco


def enabled():
    """Names of the tools the active profile may use (profile.toml -> tools = [...])."""
    return [n for n in REGISTRY if n in config.TOOLS]


def schemas():
    """The tool descriptions sent to the model with every request."""
    return [REGISTRY[n]["schema"] for n in enabled()]


def run(name, args):
    """Execute a tool call coming from the model (or from a /tool command).

    Never raises: any problem becomes an "error: ..." string, which goes back to the model
    so it can correct itself instead of the whole program crashing.
    """
    if name not in REGISTRY or name not in config.TOOLS:
        return f"error: tool '{name}' is not available"
    t = REGISTRY[name]
    if isinstance(args, str):                       # some models send the arguments as a JSON string
        try:
            args = json.loads(args)
        except json.JSONDecodeError:
            return "error: arguments were not valid JSON"
    args = {k: v for k, v in (args or {}).items() if v is not None}   # small models send null for "unset"
    if t["confirm"] and input(f"[confirm] run {name} {args}? [y/N] ").strip().lower() != "y":
        return "declined by user"
    try:
        return str(t["fn"](**args))
    except Exception as e:
        return f"error: {e}"
