"""Tests the agent loop (model asks for a tool -> tool runs -> model answers) with a FAKE Ollama
server, so it works without any model installed. Also checks that an offline server is handled."""
import json, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import config, llm, agent, tools

seen = []


class Fake(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        seen.append(body)
        last = body["messages"][-1]
        if last["role"] == "tool":
            chunks = [{"message": {"role": "assistant", "content": "Scalar curvature is "}},
                      {"message": {"role": "assistant", "content": "2."}, "done": True}]
        else:
            chunks = [{"message": {"role": "assistant", "content": "", "tool_calls": [
                {"function": {"name": "curvature", "arguments": {
                    "coords": ["theta", "phi"],
                    "metric": [["1", "0"], ["0", "sin(theta)**2"]]}}}]}, "done": True}]
        self.send_response(200); self.end_headers()
        for c in chunks:
            self.wfile.write((json.dumps(c) + "\n").encode())

    def log_message(self, *a):
        pass


def test_agent_loop():
    srv = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    config.OLLAMA_URL = f"http://127.0.0.1:{srv.server_port}"
    msgs = [{"role": "system", "content": "x"},
            {"role": "user", "content": "curvature of the unit sphere"}]
    agent.answer(msgs)
    assert msgs[-2]["role"] == "tool" and "Scalar curvature: 2" in msgs[-2]["content"]
    assert msgs[-1]["content"] == "Scalar curvature is 2."
    srv.shutdown()


def test_offline_is_handled():
    config.OLLAMA_URL = "http://127.0.0.1:1"
    try:
        llm.chat([{"role": "user", "content": "hi"}])
        assert False
    except llm.LLMUnavailable:
        pass


if __name__ == "__main__":
    test_agent_loop(); test_offline_is_handled(); print("loop ok")
