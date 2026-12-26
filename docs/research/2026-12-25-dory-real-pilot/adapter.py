"""Owned loopback adapter with run-bound, fail-closed model receipts."""
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import hashlib
import json
import os
from pathlib import Path
import urllib.request

from pathlib import Path
D = Path(os.environ["DORY_PILOT_DIR"])
MODEL = (D.parent / "dory-official-artifact/official.gguf").resolve()
ROUTE = "http://127.0.0.1:18080/v1/chat/completions"
SHA = "9cbc59e3100d768affe4372fb0cc5cbc2ed28c3e19529171aadd254f344ccd17"
seen = set()
FIELDS = {"op": {"type": "string", "enum": ["list", "read", "search", "replace", "create", "test", "finish"]},
          **{k: {"type": "string"} for k in ("path", "query", "old", "new", "text")},
          "start": {"type": "integer"}, "end": {"type": "integer"}}
SCHEMA = {"type": "object", "properties": FIELDS, "required": ["op"], "additionalProperties": False}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            if self.path != "/api/chat":
                raise ValueError("route")
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 65536:
                raise ValueError("size")
            q = json.loads(self.rfile.read(size))
            ctx = json.loads((D / "context.json").read_text(encoding="utf8"))
            key = (ctx["run_id"], ctx["case"], ctx["arm"], ctx["step"])
            if q["model"] != "dory2:bf16" or ctx["arm"] != "dory" or key in seen:
                raise ValueError("invalid context")
            seen.add(key)
            payload = {"model": str(MODEL), "messages": q["messages"], "stream": False,
                       "max_tokens": 2304, "reasoning_budget_tokens": 256,
                       "temperature": 1.0, "top_p": .95, "top_k": 0, "repeat_penalty": 1.1,
                       "chat_template_kwargs": {"enable_thinking": True},
                       "response_format": {"type": "json_schema", "json_schema": {"schema": SCHEMA}}}
            body = json.dumps(payload).encode()
            req = urllib.request.Request(ROUTE, body, {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=115) as res:
                response = json.load(res)
            actual = response.get("model")
            if not actual or Path(actual).resolve() != MODEL:
                raise ValueError("served model path mismatch")
            choice = response["choices"][0]
            msg = choice["message"]
            event = {**ctx, "captured_at": datetime.now(timezone.utc).isoformat(),
                     "route": ROUTE, "model": SHA, "response_model": actual,
                     "request_sha256": hashlib.sha256(body).hexdigest(),
                     "response_sha256": hashlib.sha256(json.dumps(response, sort_keys=True).encode()).hexdigest(),
                     "usage": response.get("usage"), "finish": choice.get("finish_reason")}
            with (D / "dory-events.jsonl").open("a", encoding="utf8") as f:
                f.write(json.dumps(event) + "\n")
            data = json.dumps({"model": "dory2:bf16", "done": True,
                 "done_reason": "length" if choice.get("finish_reason") == "length" else "stop",
                 "message": {"role": "assistant", "content": msg.get("content") or ""}}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (OSError, KeyError, ValueError) as e:
            print(json.dumps({"error": type(e).__name__}), flush=True)
            self.send_error(502, type(e).__name__)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 11435), Handler).serve_forever()
