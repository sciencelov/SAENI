"""The ONLY file that talks to a language model.

It speaks plain HTTP + JSON to a local Ollama server (standard library only, no SDK).
To use another backend later, this is the one file to change.
"""
import json
import urllib.error
import urllib.request

import config


class LLMUnavailable(Exception):
    """The model server cannot be reached or reported an error (Atlas keeps running, commands still work)."""


def chat(messages, tools=None, on_token=None):
    """Send the conversation to the model and return its reply.

    messages: list of {"role": "system"|"user"|"assistant"|"tool", "content": ...}
    tools:    JSON descriptions of callable tools (see registry.schemas())
    on_token: optional function called with every piece of text as it streams in

    Returns {"role": "assistant", "content": text, "tool_calls": [...]} where tool_calls is only
    present if the model asked to run tools instead of (or besides) answering.
    """
    body = {"model": config.MODEL, "messages": messages, "stream": True,
            "options": {"num_ctx": config.NUM_CTX}}
    if tools:
        body["tools"] = tools
    body["think"] = config.THINK        # False: skip the slow hidden reasoning pass
    req = urllib.request.Request(
        f"{config.OLLAMA_URL}/api/chat",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    text, calls = "", []
    try:
        with urllib.request.urlopen(req, timeout=config.TIMEOUT) as resp:
            # The server streams one JSON object per line ("NDJSON"), each with a small piece of
            # the answer. Printing pieces as they arrive makes slow CPUs feel much more responsive.
            for line in resp:
                if not line.strip():
                    continue
                chunk = json.loads(line)
                if "error" in chunk:
                    raise LLMUnavailable(chunk["error"])
                msg = chunk.get("message", {})
                if msg.get("content"):
                    text += msg["content"]
                    if on_token:
                        on_token(msg["content"])
                calls += msg.get("tool_calls") or []   # tool requests can arrive in any chunk
    except urllib.error.URLError as e:
        raise LLMUnavailable(f"cannot reach Ollama at {config.OLLAMA_URL} ({e.reason})")
    out = {"role": "assistant", "content": text}
    if calls:
        out["tool_calls"] = calls
    return out
