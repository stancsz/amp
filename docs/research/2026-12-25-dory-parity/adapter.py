"""Loopback adapter for the isolated AMP build. No retries or remote endpoints."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import argparse
import json
import time
import urllib.request


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            if self.path != "/api/chat":
                raise ValueError("path")
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 65536:
                raise ValueError("size")
            data = json.loads(self.rfile.read(n))
            if data["model"] != "dory2:bf16":
                raise ValueError("model")
            payload = {"model": "dory", "messages": data["messages"], "stream": False,
                       "max_tokens": 2304, "reasoning_budget_tokens": self.server.reasoning_budget,
                       "temperature": 1.0, "top_p": 0.95, "top_k": 0,
                       "repeat_penalty": self.server.repeat_penalty,
                       "chat_template_kwargs": {"enable_thinking": True}}
            if self.server.json_object:
                payload["response_format"] = {"type": "json_object"}
            if self.server.json_schema:
                call = {"type": "object", "properties": {
                    "name": {"type": "string"}, "arguments": {"type": "object"}},
                    "required": ["name", "arguments"], "additionalProperties": False}
                schema = {"oneOf": [
                    {"type": "object", "properties": {"calls": {"type": "array", "items": call,
                     "minItems": 1, "maxItems": 8}}, "required": ["calls"], "additionalProperties": False},
                    {"type": "object", "properties": {"done": {"const": True}},
                     "required": ["done"], "additionalProperties": False}]}
                payload["response_format"] = {"type": "json_schema", "json_schema": {"schema": schema}}
            start = time.perf_counter()
            request = urllib.request.Request("http://127.0.0.1:18080/v1/chat/completions",
                json.dumps(payload).encode(), {"Content-Type": "application/json"})
            with urllib.request.urlopen(request, timeout=115) as response:
                result = json.load(response)
            choice = result["choices"][0]
            usage = result.get("usage", {})
            message = choice["message"]
            # Record counts only. Do not retain reasoning text.
            print(json.dumps({"elapsed_ms": round((time.perf_counter()-start)*1000),
                "finish": choice.get("finish_reason"), "usage": usage,
                "reasoning_chars": len(message.get("reasoning_content") or ""),
                "content_chars": len(message.get("content") or "")}), flush=True)
            body = {"model": "dory2:bf16", "done": True,
                    "done_reason": "length" if choice.get("finish_reason") == "length" else "stop",
                    "message": {"role": "assistant", "content": message.get("content") or ""},
                    "prompt_eval_count": usage.get("prompt_tokens"), "eval_count": usage.get("completion_tokens")}
            encoded = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)
        except (ValueError, KeyError, OSError) as error:
            print(json.dumps({"error": type(error).__name__}), flush=True)
            self.send_error(502, type(error).__name__)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reasoning-budget", type=int, default=512)
    parser.add_argument("--json-object", action="store_true")
    parser.add_argument("--json-schema", action="store_true")
    parser.add_argument("--repeat-penalty", type=float, default=1.0)
    args = parser.parse_args()
    if not 0 <= args.reasoning_budget <= 2048:
        parser.error("reasoning budget must be between 0 and 2048")
    server = HTTPServer(("127.0.0.1", 11435), Handler)
    server.reasoning_budget = args.reasoning_budget
    server.json_object = args.json_object
    server.json_schema = args.json_schema
    server.repeat_penalty = args.repeat_penalty
    server.serve_forever()
