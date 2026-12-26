"""Loopback-only Ollama-to-llama transport for issue repair actions."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import hashlib
from datetime import datetime, timezone
import time
import urllib.request

FIELDS = {"op": {"type": "string", "enum": ["list", "read", "search", "replace", "create", "test", "finish"]},
          **{k: {"type": "string"} for k in ("path", "query", "old", "new", "text")},
          "start": {"type": "integer"}, "end": {"type": "integer"}}
SCHEMA = {"type": "object", "properties": FIELDS, "required": ["op"], "additionalProperties": False}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            if self.path != "/api/chat":
                raise ValueError("path")
            length = int(self.headers["Content-Length"])
            if not 0 < length <= 65536:
                raise ValueError("size")
            q = json.loads(self.rfile.read(length))
            if q["model"] != "dory2:bf16":
                raise ValueError("model")
            payload = {"model": "dory", "messages": q["messages"], "stream": False, "max_tokens": 2304,
                       "reasoning_budget_tokens": 256, "temperature": 1.0, "top_p": 0.95, "top_k": 0,
                       "repeat_penalty": 1.1, "chat_template_kwargs": {"enable_thinking": True},
                       "response_format": {"type": "json_schema", "json_schema": {"schema": SCHEMA}}}
            req = urllib.request.Request("http://127.0.0.1:18080/v1/chat/completions",
                json.dumps(payload).encode(), {"Content-Type": "application/json"})
            start = time.perf_counter()
            with urllib.request.urlopen(req, timeout=115) as res:
                response = json.load(res)
            choice = response["choices"][0]
            msg = choice["message"]
            print(json.dumps({"utc": datetime.now(timezone.utc).isoformat(),
                              "route": req.full_url,
                              "request_sha256": hashlib.sha256(req.data).hexdigest(),
                              "response_model": response.get("model"),
                              "elapsed_ms": round((time.perf_counter()-start)*1000),
                              "usage": response.get("usage"), "finish": choice.get("finish_reason"),
                              "reasoning_chars": len(msg.get("reasoning_content") or "")}), flush=True)
            body = json.dumps({"model": "dory2:bf16", "done": True,
                               "done_reason": "length" if choice.get("finish_reason") == "length" else "stop",
                               "message": {"role": "assistant", "content": msg.get("content") or ""}}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (ValueError, KeyError, OSError) as e:
            print(json.dumps({"error": type(e).__name__}), flush=True)
            self.send_error(502, type(e).__name__)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 11435), Handler).serve_forever()
