"""Local Codex app-server transport for AMP Swarm.

Only the caller authorizes and records sends. A timeout after turn/start has
unknown delivery status and must be reconciled before retrying.
"""
import json
import queue
import shutil
import subprocess
import threading
import time
from pathlib import Path


class CodexError(RuntimeError):
    """A transport or protocol failure."""


class DeliveryUncertain(CodexError):
    """A turn may have started. Reconcile before retrying."""


class Codex:
    def __init__(self, cwd: Path, timeout: float = 180):
        self.cwd = Path(cwd).resolve()
        self.timeout = timeout
        self.proc = None
        self._queue = queue.Queue()
        self._events = []
        self._id = 0
        self._threads = set()

    def __enter__(self):
        executable = shutil.which("codex")
        if not executable:
            raise CodexError("codex executable not found")
        try:
            self.proc = subprocess.Popen(
                [executable, "app-server"], cwd=self.cwd, stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                encoding="utf-8", bufsize=1,
            )
            threading.Thread(target=self._read, daemon=True).start()
            self._request("initialize", {"clientInfo": {"name": "amp_swarm", "version": "1.0"}, "capabilities": {}})
            self._write({"method": "initialized"})
        except Exception:
            self.close()
            raise
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait(timeout=5)
            for stream in (self.proc.stdin, self.proc.stdout):
                if stream:
                    stream.close()
            self.proc = None

    def _read(self):
        try:
            for line in self.proc.stdout:
                self._queue.put(json.loads(line))
        except (ValueError, OSError):
            pass
        finally:
            self._queue.put(None)

    def _write(self, obj):
        try:
            self.proc.stdin.write(json.dumps(obj) + "\n")
            self.proc.stdin.flush()
        except (AttributeError, OSError, ValueError) as exc:
            raise CodexError("app-server write failed") from exc

    def _receive(self, deadline):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise CodexError("app-server timeout")
        try:
            obj = self._queue.get(timeout=remaining)
        except queue.Empty as exc:
            raise CodexError("app-server timeout") from exc
        if not isinstance(obj, dict):
            raise CodexError("app-server closed or invalid response")
        # No approvals or other server-initiated operations are authorized.
        if "method" in obj and "id" in obj:
            self._write({"id": obj["id"], "error": {"code": -32601, "message": "Unsupported request"}})
            return {}
        return obj

    def _request(self, method, params):
        self._id += 1
        request_id = self._id
        self._write({"id": request_id, "method": method, "params": params})
        deadline = time.monotonic() + self.timeout
        while True:
            obj = self._receive(deadline)
            if obj.get("id") == request_id:
                if "error" in obj or not isinstance(obj.get("result"), dict):
                    raise CodexError(f"app-server rejected {method}")
                return obj["result"]
            if "method" in obj:
                self._events.append(obj)

    def _settings(self):
        return {"cwd": str(self.cwd), "model": "gpt-6-luna",
                "approvalPolicy": "never", "sandbox": "read-only"}

    @staticmethod
    def _thread_id(result):
        thread = result.get("thread", {})
        tid = thread.get("id")
        if not isinstance(tid, str) or not tid:
            raise CodexError("missing thread id")
        if result.get("model") != "gpt-6-luna":
            raise CodexError("unexpected model")
        return tid

    def start(self, title: str) -> str:
        if not title.strip():
            raise CodexError("empty thread title")
        result = self._request("thread/start", {**self._settings(), "ephemeral": False})
        tid = self._thread_id(result)
        self._request("thread/name/set", {"threadId": tid, "name": title})
        self._threads.add(tid)
        return tid

    def turn(self, thread_id: str, prompt: str) -> str:
        if not thread_id or not prompt.strip():
            raise CodexError("thread and prompt required")
        if thread_id not in self._threads:
            result = self._request("thread/resume", {"threadId": thread_id, "excludeTurns": True, **self._settings()})
            if self._thread_id(result) != thread_id:
                raise CodexError("unexpected thread id")
            self._threads.add(thread_id)
        try:
            result = self._request("turn/start", {"threadId": thread_id,
                "input": [{"type": "text", "text": prompt, "text_elements": []}],
                "model": "gpt-6-luna", "effort": "medium", "approvalPolicy": "never"})
            turn_id = result["turn"]["id"]
            deadline = time.monotonic() + self.timeout
            messages = []
            while True:
                if self._events:
                    obj = self._events.pop(0)
                else:
                    obj = self._receive(deadline)
                params = obj.get("params", {})
                if params.get("threadId") != thread_id:
                    continue
                if obj.get("method") == "item/completed" and params.get("turnId") == turn_id:
                    item = params.get("item", {})
                    if item.get("type") == "agentMessage" and isinstance(item.get("text"), str) and item.get("phase") in (None, "final_answer"):
                        messages.append(item["text"])
                    continue
                if obj.get("method") != "turn/completed":
                    continue
                turn = params.get("turn", {})
                if turn.get("id") != turn_id:
                    continue
                if turn.get("status") != "completed":
                    raise CodexError("turn did not complete")
                if not messages:
                    messages = [item["text"] for item in turn.get("items", [])
                                if item.get("type") == "agentMessage" and isinstance(item.get("text"), str)
                                and item.get("phase") in (None, "final_answer")]
                if not messages:
                    raise CodexError("turn has no final assistant message")
                return messages[-1]
        except (CodexError, KeyError) as exc:
            raise DeliveryUncertain("turn delivery uncertain; inspect thread before retrying") from exc
