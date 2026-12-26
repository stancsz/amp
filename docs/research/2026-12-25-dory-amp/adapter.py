"""Loopback-only Ollama chat adapter for the pinned llama.cpp Dory server.

For the isolated AMP build only. Start llama-server on 127.0.0.1:18080.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import urllib.error
import urllib.request


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/api/chat":
            self.send_error(404)
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 65536:
                raise ValueError("invalid length")
            data = json.loads(self.rfile.read(n))
            if data.get("model") != "dory2:bf16":
                raise ValueError("unexpected model")
            opts = data.get("options", {})
            payload = {"model": "dory", "messages": data["messages"], "stream": False,
                       "max_tokens": opts.get("num_predict", 64), "temperature": opts.get("temperature", 0.2),
                       "top_p": opts.get("top_p", 0.95), "top_k": opts.get("top_k", 20),
                       "chat_template_kwargs": {"enable_thinking": False}}
            req = urllib.request.Request("http://127.0.0.1:18080/v1/chat/completions",
                                         json.dumps(payload).encode(), {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=115) as response:
                result = json.load(response)
            choice = result["choices"][0]
            usage = result.get("usage", {})
            body = {"model": "dory2:bf16", "done": True,
                    "done_reason": "length" if choice.get("finish_reason") == "length" else "stop",
                    "message": {"role": "assistant", "content": choice["message"].get("content") or ""},
                    "prompt_eval_count": usage.get("prompt_tokens"), "eval_count": usage.get("completion_tokens")}
            encoded = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)
        except (ValueError, KeyError, OSError, urllib.error.URLError) as error:
            self.send_error(502, type(error).__name__)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 11435), Handler).serve_forever()
