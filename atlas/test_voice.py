"""Whole voice path with fakes (no microphone, speaker or model needed):
fake transcription -> agent -> fake Ollama -> sentences handed to a fake speaker; also "remember that ..."."""
import builtins, threading
from http.server import HTTPServer

import agent, config, listen, speech
from test_loop import Fake

spoken = []


def test_voice_chat(tmp_path):
    srv = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    config.OLLAMA_URL = f"http://127.0.0.1:{srv.server_port}"
    config.MEMORY_FILE = tmp_path / "memory.md"
    config.PERSONA_FILE = tmp_path / "persona.md"
    speech.default_backend = lambda: spoken.append
    listen.record = lambda: b"fake"
    listen.transcribe = lambda audio: "curvature of the unit sphere"
    inputs = iter(["", "remember that I study at KIT", "/exit"])
    builtins.input = lambda prompt="": next(inputs)
    agent.chat(voice=True)
    assert any("Scalar curvature is 2" in s for s in spoken)
    assert "I study at KIT" in config.MEMORY_FILE.read_text()
    assert config.PERSONA_FILE.exists()
    srv.shutdown()


if __name__ == "__main__":
    import pathlib, tempfile
    test_voice_chat(pathlib.Path(tempfile.mkdtemp()))
    print("voice ok")
